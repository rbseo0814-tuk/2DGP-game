import json
import os
from pico2d import *
import game_framework
import modes.play_mode as play_mode
import modes.title_mode as title_mode
from objects.background import Background
from config import SCREEN_W, SCREEN_H, SAVE_FILE

LAST_DAY = 5    # 마지막 근무 날짜 (클리어하면 전역 엔딩)

result = ''     # play_mode가 넘겨주는 결과 문구 (예: '근무 완료', '패배: 적군 도착')
score = 0
cleared = False # 클리어했는지 → 다음 날 / 패배 → 같은 날
day = 1         # 방금 끝난 근무 날짜
font = None
background = None   # 전역 엔딩에서만 사용
shade = None


def init():
    global font, background, shade
    font = load_font('resource/font/Galmuri11.ttf', 32)
    background = Background()
    shade = load_image('resource/image/dark.png')
    shade.opacify(0.5)

    # 이어하기 저장: 클리어하면 다음 날짜 저장, 전역하면 저장 삭제
    if is_ending():
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
    elif cleared:
        with open(SAVE_FILE, 'w', encoding='utf-8') as f:
            json.dump({'day': day + 1}, f)

def finish():
    global font, background, shade
    font = background = shade = None

def pause():
    pass

def resume():
    pass

def is_ending():                # 마지막 날 클리어 → 전역
    return cleared and day == LAST_DAY

def handle_events():
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_t:
            game_framework.change_mode(title_mode)
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_RETURN:
            if is_ending():
                game_framework.change_mode(title_mode)          # 전역 후엔 타이틀로
                return
            if cleared:
                play_mode.day = day + 1                         # 다음 날
            else:
                play_mode.day = day                             # 같은 날 다시
            game_framework.change_mode(play_mode)
            return

def update():
    pass

def render():
    clear_canvas()
    cx, cy = SCREEN_W // 2, SCREEN_H // 2
    if is_ending():
        background.draw()
        shade.draw(cx, cy, SCREEN_W, SCREEN_H)
        font.draw(cx - 150, cy + 100, '전역!', (255, 230, 120))
        font.draw(cx - 150, cy + 40, f'{LAST_DAY}일간의 야간 근무를 무사히 마쳤습니다', (255, 255, 255))
        font.draw(cx - 150, cy - 20, f'점수 {score}', (255, 255, 255))
        font.draw(cx - 150, cy - 100, 'Enter 타이틀로 · ESC 종료', (180, 180, 180))
        update_canvas()
        return

    draw_rectangle(0, 0, SCREEN_W, SCREEN_H, 0, 0, 0, 255, True)     # 검은 배경
    title = f'{day}일 차 {result}'
    if cleared:
        guide = f'Enter 다음 근무 ({day + 1}일 차) · T 타이틀로 · ESC 종료'
    else:
        guide = f'Enter 다시 근무 ({day}일 차) · T 타이틀로 · ESC 종료'
    font.draw(cx - 150, cy + 60, title, (255, 255, 255))
    font.draw(cx - 150, cy, f'점수 {score}', (255, 255, 255))
    font.draw(cx - 150, cy - 80, guide, (180, 180, 180))
    update_canvas()
