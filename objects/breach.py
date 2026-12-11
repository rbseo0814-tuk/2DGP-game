from pico2d import load_image, load_font, draw_rectangle
import game_framework
import game_world
from objects.visitor import Visitor
from objects.effects import SpeechBubble

BREACH_TIME = 2.0           # 철조망을 뚫는 데 걸리는 시간(초)
RUSH_SPEED = 220            # 뚫고 나온 적군 속도(px/s)
GROUND_Y = 120              # 바닥선
CREW_SPEED = 300            # 수리반 이동 속도(px/s)
CREW_GAP = 70               # 수리반 사이 간격(px)
REPAIR_TIME = 1.0           # 도착 후 수리 시간(초)
FRAME_W, FRAME_H = 96, 160
CREW_LOOKS = [160, 320, 320]    # visitor_sheet 줄: 행보관(당직사관 복장) + 병사 둘(순찰조 복장)
SHADOW_ROW = 0


class Breach:                   # 철책 아래를 파고드는 적 (클릭하면 수리반 출동)
    image = None
    font = None

    def __init__(self, darkness, x):
        if Breach.image is None:
            Breach.image = load_image('resource/image/visitor_sheet.png')
            Breach.font = load_font('resource/font/Galmuri11.ttf', 20)
        self.darkness = darkness
        self.x = x
        self.elapsed = 0        # 파고든 시간(초)
        self.repairing = False  # 클릭으로 막았는지 (적은 달아남, 수리반이 오는 중)

    def is_clickable(self, x, y):
        return (not self.repairing and self.darkness.is_visible(self.x)
                and self.x - 60 <= x <= self.x + 60 and GROUND_Y <= y <= GROUND_Y + 200)

    def repair(self):           # 클릭: 적은 달아나고 왼쪽에서 수리반 출동
        self.repairing = True
        game_world.add_object(RepairCrew(self), 2)

    def update(self):
        if self.repairing:
            return
        self.elapsed += game_framework.frame_time
        if self.elapsed >= BREACH_TIME:     # 뚫림 → 빠른 적군 돌진, 구멍은 남지 않음
            rusher = Visitor(self.darkness, 'enemy', RUSH_SPEED)
            rusher.x = self.x
            game_world.add_object(rusher, 1)
            game_world.remove_object(self)

    def draw(self):
        if not self.darkness.is_visible(self.x):
            return
        progress = min(1.0, self.elapsed / BREACH_TIME)
        hole_w = 20 + 60 * progress                 # 철조망 구멍이 점점 넓어짐
        draw_rectangle(self.x - hole_w / 2, GROUND_Y + 10, self.x + hole_w / 2, GROUND_Y + 90, 10, 10, 12, 255, True)
        if self.repairing:
            return
        self.image.clip_draw(0, SHADOW_ROW, FRAME_W, FRAME_H, self.x, GROUND_Y + 50, FRAME_W, 100)  # 웅크린 실루엣
        bar_y = GROUND_Y + 120                      # 진행 바 + 안내
        draw_rectangle(self.x - 40, bar_y, self.x - 40 + 80 * progress, bar_y + 8, 230, 60, 60, 255, True)
        draw_rectangle(self.x - 40, bar_y, self.x + 40, bar_y + 8, 255, 255, 255)
        self.font.draw(self.x - 80, bar_y + 25, '철조망 침투! 클릭', (255, 90, 90))


class RepairCrew:               # 행보관 + 병사들: 왼쪽에서 달려와 수리하고 함께 사라짐
    def __init__(self, breach):
        self.breach = breach
        self.x = -60            # 맨 앞(행보관) 위치, 뒤로 CREW_GAP씩
        self.frame = 0
        self.arrived = False
        self.elapsed = 0

    def update(self):
        if not self.arrived:
            self.x += CREW_SPEED * game_framework.frame_time
            self.frame = (self.frame + 8 * game_framework.frame_time) % 4
            if self.x >= self.breach.x - 40:
                self.x = self.breach.x - 40
                self.arrived = True
                self.frame = 0
                game_world.add_object(SpeechBubble('철조망 수리!', self.x, GROUND_Y + FRAME_H + 10), 3)
        else:
            self.elapsed += game_framework.frame_time
            if self.elapsed >= REPAIR_TIME:
                game_world.remove_object(self.breach)
                game_world.remove_object(self)

    def draw(self):             # 오른쪽으로 걸으니 좌우 반전
        for i, row in enumerate(CREW_LOOKS):
            Breach.image.clip_composite_draw(int(self.frame) * FRAME_W, row, FRAME_W, FRAME_H, 0, 'h',
                                             self.x - i * CREW_GAP, GROUND_Y + FRAME_H / 2, FRAME_W, FRAME_H)
