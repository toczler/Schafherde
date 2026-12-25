"""Gemeinsames Aussehen der Pygame-Demos."""

import numpy as np
import pygame

from steuerungsverhalten import heading

BG_COLOR = (24, 110, 40)
SHEEP_COLOR = (240, 240, 240)
HEAD_COLOR = (40, 40, 40)
DOG_COLOR = (230, 140, 50)
RADIUS_COLOR = (90, 150, 90)
SHEEP_TRAIL_COLOR = (130, 180, 140)
DOG_TRAIL_COLOR = (170, 130, 60)
INFO_COLOR = (250, 250, 250)


def to_int_pair(v: np.ndarray) -> tuple[int, int]:
    return int(v[0]), int(v[1])


def draw_sheep(screen: pygame.Surface, pos: np.ndarray, vel: np.ndarray) -> None:
    pygame.draw.circle(screen, SHEEP_COLOR, to_int_pair(pos), 9)
    pygame.draw.circle(screen, HEAD_COLOR, to_int_pair(pos + heading(vel) * 9), 4)


def draw_dog(screen: pygame.Surface, pos: np.ndarray, vel: np.ndarray) -> None:
    pygame.draw.circle(screen, DOG_COLOR, to_int_pair(pos), 10)
    pygame.draw.circle(screen, HEAD_COLOR, to_int_pair(pos + heading(vel) * 10), 4)


def draw_radius(screen: pygame.Surface, pos: np.ndarray, radius: float) -> None:
    pygame.draw.circle(screen, RADIUS_COLOR, to_int_pair(pos), int(radius), 1)


def draw_trail(screen: pygame.Surface, trail, color: tuple[int, int, int]) -> None:
    if len(trail) > 1:
        pygame.draw.lines(screen, color, False, list(trail), 2)


def draw_cross(screen: pygame.Surface, pos: np.ndarray, color: tuple[int, int, int], size: int = 6) -> None:
    x, y = to_int_pair(pos)
    pygame.draw.line(screen, color, (x - size, y - size), (x + size, y + size), 2)
    pygame.draw.line(screen, color, (x - size, y + size), (x + size, y - size), 2)


def draw_text(screen: pygame.Surface, font: pygame.font.Font, lines: list[str]) -> None:
    for n, text in enumerate(lines):
        screen.blit(font.render(text, True, INFO_COLOR), (16, 14 + 26 * n))
