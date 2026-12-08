from pico2d import load_font, draw_rectangle
from config import SCREEN_W, STAGES
from objects.guard import FOCUS_MAX, WAKE_TAP_COUNT
from objects.clock import SHIFT_MINUTES

BAR_X, BAR_Y = 20, 650      # 집중력 바 왼쪽 아래
BAR_W, BAR_H = 300, 20


class Hud:
    def __init__(self, guard, darkness, clock, day):
        self.guard = guard
        self.darkness = darkness
        self.clock = clock
        self.day = day              # 몇 일 차 근무인지 (근무 중엔 안 바뀜)
        self.font = load_font('resource/font/Galmuri11.ttf', 24)

    def update(self):
        pass

    def draw(self):
        self.font.draw(BAR_X, BAR_Y + BAR_H + 20, '집중력', (255, 255, 255))

        fill_w = BAR_W * self.guard.focus / FOCUS_MAX
        if fill_w > 0:
            draw_rectangle(BAR_X, BAR_Y, BAR_X + fill_w, BAR_Y + BAR_H, 255, 210, 0, 255, True)
        draw_rectangle(BAR_X, BAR_Y, BAR_X + BAR_W, BAR_Y + BAR_H, 255, 255, 255)

        call_word, answer = STAGES[self.day]['password']      # 오늘의 암구호 (화면 상단 가운데)
        self.font.draw(SCREEN_W // 2 - 130, BAR_Y + BAR_H + 20, f'암구호 {call_word} / 답어 {answer}', (255, 230, 120))

        self.font.draw(SCREEN_W - 200, BAR_Y + BAR_H + 20, f'{self.day}일 차', (255, 255, 255))
        self.font.draw(SCREEN_W - 100, BAR_Y + BAR_H + 20, self.clock.time_text(), (255, 255, 255))
        left_min = SHIFT_MINUTES - self.clock.minutes()
        self.font.draw(SCREEN_W - 200, BAR_Y + BAR_H // 2, f'교대까지 {left_min}분', (255, 255, 255))
        self.font.draw(SCREEN_W - 200, BAR_Y - 20, f'점수 {self.guard.score}', (255, 255, 255))

        state = self.guard.state_machine.cur_state
        if state == self.guard.SLEEP:       # 잠들었을 때 깨우는 방법 안내 (근무자 머리 위)
            self.font.draw(self.guard.x - 80, self.guard.y + 110,
                           f'Space 연타! {state.tap_count}/{WAKE_TAP_COUNT}', (255, 220, 60))
        elif self.guard.jammed:             # 기능고장 안내 (근무자 머리 위)
            text = '처치 중…' if self.guard.clear_left > 0 else '기능고장! G'
            self.font.draw(self.guard.x - 60, self.guard.y + 110, text, (255, 90, 90))

        # 디버그: 현재 상태 (최종 제출 전 제거)
        state = self.guard.state_machine.cur_state
        text = type(state).__name__.upper()
        if state == self.guard.SLEEP:
            text += f' {state.tap_count}/{WAKE_TAP_COUNT}'
        self.font.draw(BAR_X + BAR_W + 20, BAR_Y + BAR_H // 2, text, (255, 255, 255))
        self.font.draw(BAR_X, BAR_Y - 20, f'어둠 {int(self.darkness.ratio * 100)}%', (255, 255, 255))
