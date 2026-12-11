from pico2d import*
from sdl2.sdlmixer import Mix_HaltChannel
from sdl2 import SDL_GetKeyboardState, SDL_SCANCODE_DOWN
from pico2d.pico2d import Event
import game_world
import game_framework
from objects.background import Background
from objects.guard import Guard
from objects.hud import Hud
from objects.darkness import Darkness
from objects.clock import Clock
from objects.spawner import Spawner
from objects.tutorial import Tutorial
from objects.relief import Relief
from objects.breach import Breach
from config import STAGES, POST_X, SCREEN_W, SCREEN_H
import modes.result_mode as result_mode
import modes.pause_mode as pause_mode

day = 1     # 몇 일 차 근무인지 (결과 화면이 다음 날·같은 날로 바꿈)
guard = None
darkness = None
clock = None
defeat_reason = None    # 판정 시점(update)까지 미뤄 둔 패배 원인 (예: 오인 사격)
relief = None           # 근무 종료 때 오는 교대자 (오기 전엔 None)
bgm = None

# 디버그 키 (최종 제출 전 제거) — 화면 표시 없이 콘솔 출력만, 켠 상태는 다음 판에도 유지
DEBUG_SPEED = 4.0
fast = False            # T: 4배속
invincible = False      # I: 무적 (패배 판정 끔, 도착한 적은 제거)
DAY_KEYS = {SDLK_1: 1, SDLK_2: 2, SDLK_3: 3, SDLK_4: 4, SDLK_5: 5}     # 1~5: 그 날짜로 바로 시작

def handle_debug_key(key):      # 디버그 키면 처리하고 True
    global day, fast, invincible
    if key in DAY_KEYS:
        import modes.play_mode as this_mode     # 자기 모듈을 change_mode에 넘기려고
        day = DAY_KEYS[key]
        print(f'[디버그] {day}일 차 시작')
        game_framework.change_mode(this_mode)
    elif key == SDLK_t:
        fast = not fast
        print(f'[디버그] 4배속 {"켬" if fast else "끔"}')
    elif key == SDLK_i:
        invincible = not invincible
        print(f'[디버그] 무적 {"켬" if invincible else "끔"}')
    else:
        return False
    return True

def init():
    global guard, darkness, clock, defeat_reason, relief, bgm
    defeat_reason = None
    relief = None

    bgm = load_music('resource/sound/bgm.wav')
    bgm.set_volume(48)
    bgm.repeat_play()

    background = Background()
    game_world.add_object(background, 0)

    guard = Guard(STAGES[day]['focus_mul'], STAGES[day]['password'][0])
    game_world.add_object(guard, 2)

    darkness = Darkness(guard)
    game_world.add_object(darkness, 4)

    clock = Clock()
    game_world.add_object(clock, 5)

    spawner = Spawner(STAGES[day], clock, darkness)
    game_world.add_object(spawner, 5)

    hud = Hud(guard, clock, day)
    game_world.add_object(hud, 5)

    if STAGES[day].get('tutorial'):     # 1일 차에만 조작 안내
        game_world.add_object(Tutorial(), 5)

def finish():
    global guard, darkness, clock, bgm
    bgm.stop()
    bgm = None
    Mix_HaltChannel(-1)         # 남은 효과음(코골이 등) 모두 멈춤
    game_world.clear()
    guard = None
    darkness = None
    clock = None

def pause():
    pass

def resume():
    # 일시정지 중에 ↓를 뗐으면 KEYUP을 못 받았으므로, 아직 졸고 있으면 키 뗌을 대신 넘겨줌
    if guard.state_machine.cur_state == guard.DOZE and not SDL_GetKeyboardState(None)[SDL_SCANCODE_DOWN]:
        e = Event(SDL_KEYUP)
        e.key = SDLK_DOWN
        guard.handle_event(e)

def handle_events():
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.push_mode(pause_mode)    # 일시정지 (근무는 멈춘 채 아래에 남음)
            return
        elif event.type == SDL_MOUSEBUTTONDOWN:
            click(event.x, SCREEN_H - 1 - event.y)  # SDL은 위가 0 → pico2d 좌표로 뒤집기
        elif event.type == SDL_KEYDOWN and handle_debug_key(event.key):
            if event.key in DAY_KEYS:               # 모드가 바뀌었으면 남은 이벤트 무시
                return
        else:
            guard.handle_event(event)

def shoot():
    # 보이는 접근자 중 가장 가까운(x가 가장 작은) 1명을 맞힘. 맞힌 접근자를 돌려줌, 없으면 None
    global defeat_reason
    targets = [v for v in game_world.world[1] if v.is_target() and darkness.is_visible(v.x)]
    if not targets:
        return None
    target = min(targets, key=lambda v: v.x)
    target.hit()
    if not target.is_enemy():
        defeat_reason = '패배: 오인 사격'    # 바로 끝내지 않고 update에서 판정
    return target

def challenge():
    # 아직 수하 받지 않은 보이는 접근자 중 가장 가까운 1명에게 수하. 대상이 없으면 None
    targets = [v for v in game_world.world[1] if v.is_approaching() and darkness.is_visible(v.x)]
    if not targets:
        return None
    target = min(targets, key=lambda v: v.x)
    target.challenge()
    return target

def click(x, y):
    # 철조망 침투를 클릭하면 수리반 출동 (+50)
    for o in game_world.world[2]:
        if isinstance(o, Breach) and o.is_clickable(x, y):
            o.repair()
            guard.score += 50
            return

def end_shift(text, cleared=False):
    result_mode.result = text
    result_mode.score = guard.score
    result_mode.cleared = cleared
    result_mode.day = day
    game_framework.change_mode(result_mode)

def update():
    global relief, defeat_reason
    if fast:                                # 디버그 4배속: 이번 프레임 시간만 늘림 (다음 프레임에 다시 계산됨)
        game_framework.frame_time *= DEBUG_SPEED
    game_world.update()

    # 승패 판정: 한 곳에 모아서, 패배를 먼저
    if invincible:                          # 디버그 무적: 오인 사격 패배 무시
        defeat_reason = None
    if defeat_reason:
        end_shift(defeat_reason)
        return
    if guard.is_napping() and not invincible:
        for v in game_world.world[1]:
            if v.kind == 'officer' and v.state_machine.cur_state != v.DOWN and v.x < SCREEN_W / 2:
                end_shift('패배: 발각')
                return
    for v in list(game_world.world[1]):
        if v.is_target() and v.x <= POST_X:
            if invincible and v.is_enemy():     # 디버그 무적: 도착한 적은 그냥 제거
                game_world.remove_object(v)
                continue
            if v.kind == 'spy':
                end_shift('패배: 위장 적군 침투')
                return
            if v.kind == 'enemy':
                end_shift('패배: 적군 도착')
                return
            if v.is_approaching():          # 아군이 수하 없이 도착
                if v.kind == 'patrol':
                    guard.score -= 50       # 순찰조 미수하 감점
                v.arrive()                  # 복귀(LEAVE)
    if clock.is_over():
        if relief is None:                  # 교대 시간 → 교대자 출발
            relief = Relief(guard)
            game_world.add_object(relief, 2)
        elif relief.done:                   # 교대자 도착·인사 끝 → 근무 완료
            end_shift('근무 완료', cleared=True)

def render():
    clear_canvas()
    game_world.render()
    update_canvas()