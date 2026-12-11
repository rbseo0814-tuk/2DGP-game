from pico2d import load_image
import game_framework
import game_world
from objects.effects import SpeechBubble

RELIEF_SPEED = 200          # px/s
RELIEF_GAP = 80             # 근무자 왼쪽 이 거리에서 멈춤
RELIEF_TALK_TIME = 1.0      # 도착 후 말하고 서 있는 시간(초)
RELIEF_H = 160
FRAME_W, FRAME_H = 96, 160
PATROL_ROW = 320            # visitor_sheet.png의 순찰조 줄 (교대자도 같은 아군 복장)
WALK_FRAMES = 4
WALK_FPS = 8.0


class Relief:                   # 근무 종료 때 오는 교대자 (연출용, 판정 없음)
    def __init__(self, guard):
        self.image = load_image('resource/image/visitor_sheet.png')
        self.guard = guard
        self.x, self.y = -30, guard.y      # 화면 왼쪽 밖(위병소 쪽)에서 출발
        self.frame = 0
        self.arrived = False
        self.elapsed = 0        # 도착 후 지난 게임 시간(초)
        self.done = False       # 연출이 끝났는지 → play_mode가 근무 완료 처리

    def update(self):
        if not self.arrived:
            self.x += RELIEF_SPEED * game_framework.frame_time
            self.frame = (self.frame + WALK_FPS * game_framework.frame_time) % WALK_FRAMES
            if self.x >= self.guard.x - RELIEF_GAP:
                self.x = self.guard.x - RELIEF_GAP
                self.arrived = True
                self.frame = 0
                game_world.add_object(SpeechBubble('근무 교대하겠습니다!', self.x, self.y + RELIEF_H / 2 + 10), 3)
        else:
            self.elapsed += game_framework.frame_time
            if self.elapsed >= RELIEF_TALK_TIME:
                self.done = True

    def draw(self):             # 오른쪽으로 걸으니 좌우 반전 (레이어 2라 어둠 속이면 가려짐)
        self.image.clip_composite_draw(int(self.frame) * FRAME_W, PATROL_ROW, FRAME_W, FRAME_H, 0, 'h',
                                       self.x, self.y, FRAME_W, FRAME_H)
