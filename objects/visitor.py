import math
import random
from pico2d import load_image
import game_framework
import game_world
from config import SCREEN_W
from objects.state_machine import StateMachine, hit, challenge, time_out, arrive
from objects.effects import SpeechBubble

ENEMY_SPEED = 40            # px/s (적군은 날짜별 값을 받음)
PATROL_SPEED = 50
OFFICER_SPEED = 60
VISITOR_H = 160             # 프레임 높이
DOWN_DURATION = 1.0         # 쓰러진 뒤 사라질 때까지(초)
CHALLENGE_STOP = 1.0        # 수하 받고 멈춰 있는 시간(초)
REVEAL_TIME = 0.5           # 정체 공개 후 서 있는 시간(초)

FRAME_W, FRAME_H = 96, 160
WALK_FRAMES = 4
WALK_FPS = 6.0              # 걷기 애니메이션 초당 프레임
SHEET_ROW = {               # visitor_sheet.png 줄의 아래쪽 y (pico2d는 아래가 0)
    'enemy': 480,
    'patrol': 320,
    'officer': 160,
    'shadow': 0,            # 정체 공개 전 회색 실루엣
}
FAKE_ANSWERS = ['담배', '한라', '바람', '은하', '만세', '장미', '구름', '태양']    # 위장 적군이 대는 틀린 답어 후보


class Approach:
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        pass

    def exit(self, e):
        pass

    def do(self):
        self.visitor.x -= self.visitor.speed * game_framework.frame_time
        self.visitor.walk()

    def draw(self):                 # 아직 정체 공개 전: 회색 실루엣
        self.visitor.draw_sprite('shadow')


class Challenged:
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        self.elapsed = 0            # 수하 받은 뒤 지난 게임 시간(초)
        self.visitor.frame = 0      # 멈춰 섬

    def exit(self, e):
        pass

    def do(self):                   # 멈춰 있음
        self.elapsed += game_framework.frame_time
        if self.elapsed >= CHALLENGE_STOP:
            self.visitor.state_machine.handle_state_event(('TIME_OUT', 0))

    def draw(self):
        self.visitor.draw_sprite('shadow')


class Revealed:
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        v = self.visitor
        v.revealed = True
        game_world.add_object(SpeechBubble(v.reply_text(), v.x, v.y + VISITOR_H / 2 + 10), 3)
        self.elapsed = 0

    def exit(self, e):
        pass

    def do(self):                   # 서서 응답
        self.elapsed += game_framework.frame_time
        if self.elapsed >= REVEAL_TIME:
            self.visitor.state_machine.handle_state_event(('TIME_OUT', 0))

    def draw(self):                 # 정체 공개: 종류별 모습
        self.visitor.draw_sprite(self.visitor.look)


class Attack:                       # 적군: 정체 공개 후 계속 접근
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        pass

    def exit(self, e):
        pass

    def do(self):
        self.visitor.x -= self.visitor.speed * game_framework.frame_time
        self.visitor.walk()

    def draw(self):
        self.visitor.draw_sprite(self.visitor.look)


class Leave:                        # 아군: 오른쪽으로 복귀, 화면 밖에서 제거
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        pass

    def exit(self, e):
        pass

    def do(self):
        self.visitor.x += self.visitor.speed * game_framework.frame_time
        self.visitor.walk()
        if self.visitor.x > SCREEN_W + 50:
            game_world.remove_object(self.visitor)

    def draw(self):                 # 오른쪽으로 걸으니 좌우 반전
        self.visitor.draw_sprite(self.visitor.look, 'h')


class Down:
    def __init__(self, visitor):
        self.visitor = visitor

    def enter(self, e):
        self.elapsed = 0
        self.visitor.frame = 0

    def exit(self, e):
        pass

    def do(self):
        self.elapsed += game_framework.frame_time
        if self.elapsed >= DOWN_DURATION:
            game_world.remove_object(self.visitor)

    def draw(self):                 # 90도 눕혀서 바닥에 그림 (정체 공개 전이면 실루엣)
        v = self.visitor
        row = SHEET_ROW[v.look if v.revealed else 'shadow']
        ground = v.y - VISITOR_H / 2
        v.image.clip_composite_draw(0, row, FRAME_W, FRAME_H, math.pi / 2, '',
                                    v.x, ground + 20, FRAME_W, FRAME_H)


class Visitor:
    image = None                    # 모든 접근자가 같이 쓰는 시트 (처음 한 번만 로드)

    def __init__(self, darkness, kind, enemy_speed=ENEMY_SPEED, answer='담배'):
        if Visitor.image is None:
            Visitor.image = load_image('resource/image/visitor_sheet.png')
        self.darkness = darkness
        self.kind = kind            # 'enemy' / 'patrol' / 'officer' / 'spy'(위장 적군)
        self.answer = answer        # 오늘의 답어 (아군만 앎)
        self.look = kind            # 정체 공개 후 보이는 모습 (시트 줄)
        if kind == 'enemy':
            self.speed = enemy_speed
        elif kind == 'officer':
            self.speed = OFFICER_SPEED
        else:
            self.speed = PATROL_SPEED
        if kind == 'spy':           # 위장 적군: 순찰조와 똑같이 보이고 같은 속도, 답어만 틀림
            self.look = 'patrol'
            self.answer = random.choice([w for w in FAKE_ANSWERS if w != answer])
        self.challenged = False     # 수하를 받았는지 (순찰조 미수하 감점에 사용)
        self.revealed = False       # 정체가 공개됐는지
        self.x, self.y = SCREEN_W + 30, 200     # 화면 오른쪽 밖에서 시작, 근무자와 같은 바닥
        self.frame = 0

        self.APPROACH = Approach(self)
        self.CHALLENGED = Challenged(self)
        self.REVEALED = Revealed(self)
        self.ATTACK = Attack(self)
        self.LEAVE = Leave(self)
        self.DOWN = Down(self)
        after_reveal = self.ATTACK if self.is_enemy() else self.LEAVE    # 적군(위장 포함)은 공격, 아군은 복귀
        self.state_machine = StateMachine(
            self.APPROACH,
            {
                self.APPROACH: {hit: self.DOWN, challenge: self.CHALLENGED, arrive: self.LEAVE},
                self.CHALLENGED: {hit: self.DOWN, time_out: self.REVEALED},
                self.REVEALED: {hit: self.DOWN, time_out: after_reveal},
                self.ATTACK: {hit: self.DOWN},
                self.LEAVE: {},
                self.DOWN: {},
            }
        )

    def is_enemy(self):             # 적군인지 (위장 적군 포함) → 사격 점수·도착 패배 판정
        return self.kind in ('enemy', 'spy')

    def reply_text(self):           # 수하에 대한 응답
        if self.kind == 'enemy':
            return '…'
        if self.kind == 'officer':
            return f'{self.answer}! 당직사관이다'
        return f'{self.answer}!'

    def walk(self):                 # 걷기 프레임 넘기기
        self.frame = (self.frame + WALK_FPS * game_framework.frame_time) % WALK_FRAMES

    def draw_sprite(self, row_kind, flip=''):
        left = int(self.frame) * FRAME_W
        if flip:
            self.image.clip_composite_draw(left, SHEET_ROW[row_kind], FRAME_W, FRAME_H, 0, flip,
                                           self.x, self.y, FRAME_W, FRAME_H)
        else:
            self.image.clip_draw(left, SHEET_ROW[row_kind], FRAME_W, FRAME_H, self.x, self.y)

    def hit(self):
        self.state_machine.handle_state_event(('HIT', 0))

    def is_target(self):            # 사격 대상이 될 수 있는 상태인지 (DOWN·LEAVE 제외)
        return self.state_machine.cur_state not in (self.DOWN, self.LEAVE)

    def challenge(self):
        self.challenged = True
        self.state_machine.handle_state_event(('CHALLENGE', 0))

    def arrive(self):               # 아군이 수하 없이 위병소 도착 → 복귀
        self.state_machine.handle_state_event(('ARRIVE', 0))

    def is_approaching(self):       # 수하 대상이 될 수 있는 상태인지 (아직 수하 전)
        return self.state_machine.cur_state == self.APPROACH

    def update(self):
        self.state_machine.update()

    def draw(self):
        if not self.darkness.is_visible(self.x):    # 어둠 속이면 그리지 않음
            return
        self.state_machine.draw()
