from pico2d import *
import game_framework
import game_world
import modes.title_mode as title_mode
from config import SCREEN_W, SCREEN_H

shade = None        # 멈춘 근무 화면 위 반투명 검정
title_font = None
font = None


def init():
    global shade, title_font, font
    shade = load_image('resource/image/dark.png')
    shade.opacify(0.6)
    title_font = load_font('resource/font/Galmuri11.ttf', 48)
    font = load_font('resource/font/Galmuri11.ttf', 24)

def finish():
    global shade, title_font, font
    shade = title_font = font = None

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
            game_framework.pop_mode()               # 근무로 돌아감
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_t:
            game_framework.pop_mode()               # 근무를 끝내고(finish) 타이틀로
            game_framework.change_mode(title_mode)
            return

def update():
    pass                                            # 근무(play_mode)는 update되지 않음 → 멈춤

def render():
    clear_canvas()
    game_world.render()                             # 멈춘 근무 화면
    shade.draw(SCREEN_W // 2, SCREEN_H // 2, SCREEN_W, SCREEN_H)
    cx, cy = SCREEN_W // 2, SCREEN_H // 2
    title_font.draw(cx - 100, cy + 40, '일시정지', (255, 255, 255))
    font.draw(cx - 130, cy - 30, 'ESC 계속 · T 타이틀로', (200, 200, 200))
    update_canvas()
