from pico2d import draw_rectangle, load_font, load_image
import game_framework
import game_world

FLASH_DURATION = 0.1        # 총구 화염 표시 시간(초)
FLASH_W = 32                # muzzle_flash.png 너비

BUBBLE_DURATION = 1.0       # 말풍선 표시 시간(초)
BUBBLE_FONT_SIZE = 20
BUBBLE_PAD = 8              # 글자와 테두리 사이 여백(px)


class MuzzleFlash:
    image = None                # 처음 한 번만 로드

    def __init__(self, x, y):
        if MuzzleFlash.image is None:
            MuzzleFlash.image = load_image('resource/image/muzzle_flash.png')
        self.x, self.y = x, y       # 총구 끝
        self.elapsed = 0            # 생긴 뒤 지난 게임 시간(초)

    def update(self):
        self.elapsed += game_framework.frame_time
        if self.elapsed >= FLASH_DURATION:
            game_world.remove_object(self)

    def draw(self):             # 이미지 왼쪽 끝(가장 밝은 부분)이 총구에 오도록
        self.image.draw(self.x + FLASH_W / 2, self.y)


class SpeechBubble:
    font = None                 # 모든 말풍선이 같이 쓰는 폰트 (처음 한 번만 로드)

    def __init__(self, text, x, y):
        if SpeechBubble.font is None:
            SpeechBubble.font = load_font('resource/font/Galmuri11.ttf', BUBBLE_FONT_SIZE)
        self.text = text
        self.x, self.y = x, y   # 말풍선 아래쪽 가운데
        self.elapsed = 0

    def update(self):
        self.elapsed += game_framework.frame_time
        if self.elapsed >= BUBBLE_DURATION:
            game_world.remove_object(self)

    def draw(self):
        w = len(self.text) * BUBBLE_FONT_SIZE + BUBBLE_PAD * 2     # 글자 너비는 어림값
        h = BUBBLE_FONT_SIZE + BUBBLE_PAD * 2
        left, bottom = self.x - w / 2, self.y
        draw_rectangle(left, bottom, left + w, bottom + h, 255, 255, 255, 255, True)
        draw_rectangle(left, bottom, left + w, bottom + h, 0, 0, 0)
        self.font.draw(left + BUBBLE_PAD, bottom + h / 2, self.text, (0, 0, 0))
