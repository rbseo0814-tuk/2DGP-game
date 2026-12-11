import json
import os
from pico2d import *
import game_framework
import modes.play_mode as play_mode
from objects.background import Background
from config import SCREEN_W, SCREEN_H, SAVE_FILE

BUTTON_W, BUTTON_H = 260, 56
BUTTONS = [                 # (글자, 버튼 가운데 y)
    ('새로하기', 300),
    ('이어하기', 220),
    ('종료', 140),
]

background = None
shade = None        # 배경 위 반투명 검정 (밤 분위기 + 글자 가독성)
title_font = None
font = None
mouse_x, mouse_y = 0, 0
saved_day = None    # 저장된 다음 근무 날짜 (없으면 None → 이어하기 비활성)


def load_saved_day():
    if not os.path.exists(SAVE_FILE):
        return None
    with open(SAVE_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)['day']

def init():
    global background, shade, title_font, font, saved_day
    background = Background()
    shade = load_image('resource/image/dark.png')
    shade.opacify(0.5)
    title_font = load_font('resource/font/Galmuri11.ttf', 56)
    font = load_font('resource/font/Galmuri11.ttf', 28)
    saved_day = load_saved_day()

def finish():
    global background, shade, title_font, font
    background = shade = title_font = font = None

def pause():
    pass

def resume():
    pass

def button_at(x, y):        # (x, y)에 있는 버튼 글자, 없으면 None
    for label, by in BUTTONS:
        if abs(x - SCREEN_W // 2) <= BUTTON_W // 2 and abs(y - by) <= BUTTON_H // 2:
            return label
    return None

def is_enabled(label):
    return label != '이어하기' or saved_day is not None

def press(label):
    if not is_enabled(label):
        return
    if label == '새로하기':
        play_mode.day = 1
        game_framework.change_mode(play_mode)
    elif label == '이어하기':
        play_mode.day = saved_day
        game_framework.change_mode(play_mode)
    elif label == '종료':
        game_framework.quit()

def handle_events():
    global mouse_x, mouse_y
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_MOUSEMOTION:
            mouse_x, mouse_y = event.x, SCREEN_H - 1 - event.y     # SDL은 위가 0 → pico2d 좌표로
        elif event.type == SDL_MOUSEBUTTONDOWN:
            label = button_at(event.x, SCREEN_H - 1 - event.y)
            if label:
                press(label)
                return

def update():
    pass

def render():
    clear_canvas()
    background.draw()
    shade.draw(SCREEN_W // 2, SCREEN_H // 2, SCREEN_W, SCREEN_H)
    cx = SCREEN_W // 2
    title_font.draw(cx - 230, 520, '위병소 야간 근무', (255, 255, 255))
    font.draw(cx - 85, 460, 'Night Watch', (200, 200, 200))

    hover = button_at(mouse_x, mouse_y)
    for label, by in BUTTONS:
        if not is_enabled(label):
            fill, text_color = (40, 40, 45), (110, 110, 110)
        elif label == hover:
            fill, text_color = (90, 90, 60), (255, 230, 120)
        else:
            fill, text_color = (30, 30, 40), (255, 255, 255)
        left, bottom = cx - BUTTON_W // 2, by - BUTTON_H // 2
        draw_rectangle(left, bottom, left + BUTTON_W, bottom + BUTTON_H, *fill, 255, True)
        draw_rectangle(left, bottom, left + BUTTON_W, bottom + BUTTON_H, 200, 200, 200)
        font.draw(cx - len(label) * 14, by, label, text_color)
    if saved_day is not None:
        font.draw(cx + BUTTON_W // 2 + 20, 220, f'{saved_day}일 차부터', (200, 200, 200))
    update_canvas()
