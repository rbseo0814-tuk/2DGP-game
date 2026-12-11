from pico2d import load_image, load_wav
from sdl2.sdlmixer import Mix_PlayChannel, Mix_HaltChannel     # 코골이 반복 재생을 멈추려고 채널 직접 사용
import game_framework
import game_world
from objects.effects import MuzzleFlash, SpeechBubble
import random
from objects.state_machine import StateMachine, down_down, down_up, focus_zero, time_out, space_down, wake_up, f_down, g_down

FRAMES_PER_ACTION = 4       # 상태마다 프레임 4장
FRAMES_PER_SECOND = 4.0     # 1초에 넘길 프레임 수

FOCUS_MAX = 100
AWAKE_FOCUS_RATE = -4       # 초당 집중력 변화량
DOZE_FOCUS_RATE = 12
SLEEP_FOCUS_RATE = 20

DOZE_LIMIT = 5.0            # 이 시간(초) 넘게 졸면 SLEEP
DOZE_RECOVER_DELAY = 1.0    # 졸기 시작 후 이 시간(초)이 지나야 집중력 회복 (↓ 연타 얍삽이 방지)
WAKE_DURATION = 0.5         # 화들짝 연출 시간(초)
WAKE_TAP_COUNT = 8          # SLEEP에서 깨는 데 필요한 Space 연타 수

FIRE_COOLDOWN = 0.5         # 사격 간 최소 간격(초)
FIRE_POSE_TIME = 0.3        # 사격 자세를 보여 주는 시간(초)
MUZZLE_DX, MUZZLE_DY = 47, 12   # 근무자 중심 → 총구 끝 거리(px)
JAM_CHANCE = 0.1            # 사격 시 기능고장(불발) 확률
JAM_CLEAR_TIME = 1.0        # G로 기능고장 처치하는 시간(초), 그동안 사격 불가


class Awake:
    def __init__(self, guard):
        self.guard = guard

    def enter(self, e):
        if f_down(e):               # 사격: 자기 전이로 다시 들어옴
            self.guard.fire()
        elif space_down(e):         # 수하: 자기 전이로 다시 들어옴
            self.guard.challenge()
        elif g_down(e):             # 기능고장 처치: 자기 전이로 다시 들어옴
            self.guard.clear_jam()
        else:
            self.guard.frame = 0

    def exit(self, e):
        pass

    def do(self):
        self.guard.frame = (self.guard.frame + FRAMES_PER_SECOND * game_framework.frame_time) % FRAMES_PER_ACTION
        self.guard.focus = max(0, self.guard.focus + AWAKE_FOCUS_RATE * self.guard.focus_mul * game_framework.frame_time)
        if self.guard.focus == 0:
            self.guard.state_machine.handle_state_event(('FOCUS_ZERO', 0))

    def draw(self):
        since_fire = self.guard.since_fire
        if since_fire < FIRE_POSE_TIME:     # 사격 직후: 맨 위 줄(y=640)을 0.3초 동안 한 번 재생
            fire_frame = int(since_fire / FIRE_POSE_TIME * FRAMES_PER_ACTION)
            self.guard.image.clip_draw(fire_frame * 96, 640, 96, 160, self.guard.x, self.guard.y)
        else:
            self.guard.image.clip_draw(int(self.guard.frame) * 96, 0, 96, 160, self.guard.x, self.guard.y)


class Doze:
    def __init__(self, guard):
        self.guard = guard

    def enter(self, e):
        self.guard.frame = 0
        self.elapsed = 0            # 졸기 시작 후 지난 게임 시간(초)

    def exit(self, e):
        pass

    def do(self):
        self.guard.frame = (self.guard.frame + FRAMES_PER_SECOND * game_framework.frame_time) % FRAMES_PER_ACTION
        self.elapsed += game_framework.frame_time
        if self.elapsed >= DOZE_RECOVER_DELAY:      # 짧게 끊어 졸면 회복 없음
            self.guard.focus = min(FOCUS_MAX, self.guard.focus + DOZE_FOCUS_RATE * game_framework.frame_time)
        if self.elapsed >= DOZE_LIMIT:
            self.guard.state_machine.handle_state_event(('TIME_OUT', 0))

    def draw(self):
        self.guard.image.clip_draw(int(self.guard.frame) * 96, 160, 96, 160, self.guard.x, self.guard.y)


class Sleep:
    def __init__(self, guard):
        self.guard = guard

    def enter(self, e):
        if space_down(e):           # 연타: 자기 전이로 다시 들어옴
            self.tap_count += 1
        else:                       # 처음 잠듦
            self.tap_count = 0
            self.guard.frame = 0
            self.snore_channel = Mix_PlayChannel(-1, self.guard.snore_sound.wav, -1)  # 코골이 반복

    def exit(self, e):
        if not space_down(e):       # 연타(자기 전이)가 아니라 진짜 깰 때만 코골이 멈춤
            Mix_HaltChannel(self.snore_channel)

    def do(self):
        self.guard.frame = (self.guard.frame + FRAMES_PER_SECOND * game_framework.frame_time) % FRAMES_PER_ACTION
        self.guard.focus = min(FOCUS_MAX, self.guard.focus + SLEEP_FOCUS_RATE * game_framework.frame_time)
        if self.tap_count >= WAKE_TAP_COUNT:
            self.guard.state_machine.handle_state_event(('WAKE_UP', 0))

    def draw(self):
        self.guard.image.clip_draw(int(self.guard.frame) * 96, 320, 96, 160, self.guard.x, self.guard.y)


class Wake:
    def __init__(self, guard):
        self.guard = guard

    def enter(self, e):
        self.guard.frame = 0
        self.elapsed = 0

    def exit(self, e):
        pass

    def do(self):
        self.guard.frame = (self.guard.frame + FRAMES_PER_SECOND * game_framework.frame_time) % FRAMES_PER_ACTION
        self.elapsed += game_framework.frame_time
        if self.elapsed >= WAKE_DURATION:
            self.guard.state_machine.handle_state_event(('TIME_OUT', 0))

    def draw(self):
        self.guard.image.clip_draw(int(self.guard.frame) * 96, 480, 96, 160, self.guard.x, self.guard.y)


class Guard:
    def __init__(self, focus_mul=1.0, call_word='화랑'):
        self.image = load_image('resource/image/guard_sheet.png')
        self.focus_mul = focus_mul      # 깨어 있을 때 집중력 감소 배율 (날짜별, 5일 차 1.3)
        self.call_word = call_word      # 오늘의 암구호 문어 (수하할 때 외침)
        self.x, self.y = 300, 200   # 발 위치 y=120 + 프레임 높이의 절반 80
        self.frame = 0
        self.focus = FOCUS_MAX
        self.since_fire = FIRE_COOLDOWN     # 마지막 사격 후 지난 게임 시간 (첫 발은 바로 쏠 수 있게)
        self.jammed = False                 # 기능고장 상태 (G로 처치할 때까지 사격 불가)
        self.clear_left = 0                 # 처치 남은 시간(초), 0보다 크면 처치 중
        self.score = 0

        self.gun_sound = load_wav('resource/sound/gunshot.wav')
        self.gun_sound.set_volume(64)       # 0~128
        self.challenge_sound = load_wav('resource/sound/challenge.wav')
        self.challenge_sound.set_volume(64)
        self.snore_sound = load_wav('resource/sound/snore.wav')
        self.snore_sound.set_volume(80)

        self.AWAKE = Awake(self)
        self.DOZE = Doze(self)
        self.SLEEP = Sleep(self)
        self.WAKE = Wake(self)
        self.state_machine = StateMachine(
            self.AWAKE,
            {
                self.AWAKE: {down_down: self.DOZE, focus_zero: self.SLEEP, f_down: self.AWAKE, space_down: self.AWAKE, g_down: self.AWAKE},
                self.DOZE: {down_up: self.AWAKE, time_out: self.SLEEP},
                self.SLEEP: {space_down: self.SLEEP, wake_up: self.WAKE},
                self.WAKE: {time_out: self.AWAKE},
            }
        )

    def handle_event(self, event):
        self.state_machine.handle_state_event(('INPUT', event))

    def fire(self):
        if self.since_fire < FIRE_COOLDOWN or self.jammed:
            return
        self.since_fire = 0
        if random.random() < JAM_CHANCE:    # 불발: 총이 나가지 않고 고장 상태
            self.jammed = True
            return
        self.gun_sound.play()
        game_world.add_object(MuzzleFlash(self.x + MUZZLE_DX, self.y + MUZZLE_DY), 3)

        import modes.play_mode as play_mode     # 서로 import하는 꼬임을 피하려고 함수 안에서 import
        target = play_mode.shoot()
        if target and target.is_enemy():           # 적군(위장 포함) 격퇴만 점수
            self.score += 100

    def clear_jam(self):            # G: 고장일 때만 처치 시작
        if self.jammed and self.clear_left <= 0:
            self.clear_left = JAM_CLEAR_TIME

    def is_napping(self):           # 졸거나 자는 중인지 (당직사관 발각 판정용)
        return self.state_machine.cur_state in (self.DOZE, self.SLEEP)

    def challenge(self):
        import modes.play_mode as play_mode
        if play_mode.challenge():           # 대상이 있을 때만 말풍선·소리
            self.challenge_sound.play()
            game_world.add_object(SpeechBubble(f'손들어! {self.call_word}!', self.x, self.y + 100), 3)

    def update(self):
        self.since_fire += game_framework.frame_time
        if self.clear_left > 0:             # 처치 중 → 끝나면 고장 해제
            self.clear_left -= game_framework.frame_time
            if self.clear_left <= 0:
                self.jammed = False
        self.state_machine.update()

    def draw(self):
        self.state_machine.draw()
