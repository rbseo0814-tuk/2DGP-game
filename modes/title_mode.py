from pico2d import *
import game_framework
import modes.play_mode as play_mode
from objects.background import Background
from config import SCREEN_W, SCREEN_H

background = None
shade = None        # 배경 위 반투명 검정 (밤 분위기 + 글자 가독성)
title_font = None
font = None


def init():
    global background, shade, title_font, font
    background = Background()
    shade = load_image('resource/image/dark.png')
    shade.opacify(0.5)
    title_font = load_font('resource/font/Galmuri11.ttf', 48)
    font = load_font('resource/font/Galmuri11.ttf', 24)

def finish():
    global background, shade, title_font, font
    background = shade = title_font = font = None

def pause():
    pass

def resume():
    pass

def handle_events():
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN:
            play_mode.day = 1               # 타이틀에서 시작하면 항상 1일 차
            game_framework.change_mode(play_mode)

def update():
    pass

def render():
    clear_canvas()
    background.draw()
    shade.draw(SCREEN_W // 2, SCREEN_H // 2, SCREEN_W, SCREEN_H)
    cx, cy = SCREEN_W // 2, SCREEN_H // 2
    title_font.draw(cx - 200, cy + 80, '위병소 야간 근무', (255, 255, 255))
    font.draw(cx - 200, cy + 30, 'Night Watch', (200, 200, 200))
    font.draw(cx - 200, cy - 80, '아무 키나 누르면 근무 시작 · ESC 종료', (180, 180, 180))
    update_canvas()
