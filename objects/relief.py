from pico2d import draw_rectangle
import game_framework
import game_world
from config import SCREEN_W
from objects.effects import SpeechBubble

RELIEF_SPEED = 200          # px/s
RELIEF_GAP = 80             # 근무자 오른쪽 이 거리에서 멈춤
RELIEF_TALK_TIME = 1.0      # 도착 후 말하고 서 있는 시간(초)
RELIEF_W, RELIEF_H = 60, 160    # 임시 사각형 크기 (스프라이트로 교체 예정)


class Relief:                   # 근무 종료 때 오는 교대자 (연출용, 판정 없음)
    def __init__(self, guard):
        self.guard = guard
        self.x, self.y = SCREEN_W + 30, guard.y
        self.arrived = False
        self.elapsed = 0        # 도착 후 지난 게임 시간(초)
        self.done = False       # 연출이 끝났는지 → play_mode가 근무 완료 처리

    def update(self):
        if not self.arrived:
            self.x -= RELIEF_SPEED * game_framework.frame_time
            if self.x <= self.guard.x + RELIEF_GAP:
                self.x = self.guard.x + RELIEF_GAP
                self.arrived = True
                game_world.add_object(SpeechBubble('근무 교대하겠습니다!', self.x, self.y + RELIEF_H / 2 + 10), 3)
        else:
            self.elapsed += game_framework.frame_time
            if self.elapsed >= RELIEF_TALK_TIME:
                self.done = True

    def draw(self):             # 레이어 2라 다른 접근자처럼 어둠 속이면 가려짐
        draw_rectangle(self.x - RELIEF_W / 2, self.y - RELIEF_H / 2,
                       self.x + RELIEF_W / 2, self.y + RELIEF_H / 2, 60, 140, 60, 255, True)
