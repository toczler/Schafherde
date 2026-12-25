import sys
import random
from collections import deque
import numpy as np
import pygame

from steuerungsverhalten import arrive, containment, flee, limit_vec
from zeichnen import (
    BG_COLOR,
    DOG_TRAIL_COLOR,
    HEAD_COLOR,
    SHEEP_TRAIL_COLOR,
    draw_cross,
    draw_dog,
    draw_radius,
    draw_sheep,
    draw_text,
    draw_trail,
    to_int_pair,
)

WIDTH, HEIGHT = 960, 700
FPS = 60

TRAIL_LENGTH = 240
PANIC_RADIUS = 160.0

SHEEP_MAX_SPEED = 200.0
SHEEP_MAX_FORCE = 320.0
FLEE_WEIGHT = 1.7
ARRIVE_SLOW_RADIUS = 180.0
TARGET_RADIUS = 28.0

THREAT_MAX_SPEED = 120.0
THREAT_MAX_FORCE = 130.0
THREAT_SLOW_RADIUS = 180.0
THREAT_TARGET_RADIUS = 80.0
CONTAINMENT_MARGIN = 90.0
CONTAINMENT_LOOK_AHEAD = 0.75
CONTAINMENT_WEIGHT = 1.15

MARGIN = 28


def clamp_pos(pos: np.ndarray) -> None:
    pos[0] = max(MARGIN, min(WIDTH - MARGIN, pos[0]))
    pos[1] = max(MARGIN, min(HEIGHT - MARGIN, pos[1]))


def damp_outward_velocity(pos: np.ndarray, vel: np.ndarray) -> None:
    if (pos[0] <= MARGIN and vel[0] < 0) or (pos[0] >= WIDTH - MARGIN and vel[0] > 0):
        vel[0] *= 0.15
    if (pos[1] <= MARGIN and vel[1] < 0) or (pos[1] >= HEIGHT - MARGIN and vel[1] > 0):
        vel[1] *= 0.15


def random_point() -> np.ndarray:
    return np.array(
        [
            random.uniform(MARGIN * 3, WIDTH - MARGIN * 3),
            random.uniform(MARGIN * 3, HEIGHT - MARGIN * 3),
        ],
        dtype=float,
    )


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Schafherde - Suchen/Fliehen (Pygame)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 20)

    sheep_pos = np.array([110.0, 130.0], dtype=float)
    sheep_vel = np.array([0.0, 0.0], dtype=float)

    target = np.array([WIDTH - 130.0, HEIGHT - 150.0], dtype=float)

    threat_pos = np.array([WIDTH * 0.65, HEIGHT * 0.35], dtype=float)
    angle = random.uniform(0, 2 * np.pi)
    threat_vel = np.array([np.cos(angle), np.sin(angle)], dtype=float) * THREAT_MAX_SPEED
    threat_target = random_point()

    sheep_trail: deque[tuple[int, int]] = deque(maxlen=TRAIL_LENGTH)
    threat_trail: deque[tuple[int, int]] = deque(maxlen=TRAIL_LENGTH)
    bounds = (0.0, 0.0, float(WIDTH), float(HEIGHT))

    running = True
    while running:
        # Nach einem Ruckler nicht zu weit springen.
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Näher am Rand hält die Begrenzung das Schaf auf, es käme nie an.
                target = np.clip(
                    np.array(event.pos, dtype=float),
                    CONTAINMENT_MARGIN,
                    [WIDTH - CONTAINMENT_MARGIN, HEIGHT - CONTAINMENT_MARGIN],
                )

        if np.linalg.norm(threat_pos - threat_target) < THREAT_TARGET_RADIUS:
            threat_target = random_point()

        threat_acc = arrive(
            threat_pos,
            threat_vel,
            threat_target,
            THREAT_MAX_SPEED,
            THREAT_MAX_FORCE,
            THREAT_SLOW_RADIUS,
        )
        threat_acc = threat_acc + CONTAINMENT_WEIGHT * containment(
            threat_pos,
            threat_vel,
            bounds,
            THREAT_MAX_SPEED,
            THREAT_MAX_FORCE,
            CONTAINMENT_LOOK_AHEAD,
            CONTAINMENT_MARGIN,
        )
        threat_acc = limit_vec(threat_acc, THREAT_MAX_FORCE)
        threat_vel = threat_vel + threat_acc * dt
        threat_vel = limit_vec(threat_vel, THREAT_MAX_SPEED)
        threat_pos = threat_pos + threat_vel * dt
        clamp_pos(threat_pos)

        dist_to_target = np.linalg.norm(sheep_pos - target)
        if dist_to_target < TARGET_RADIUS:
            target = random_point()
            dist_to_target = np.linalg.norm(sheep_pos - target)

        f_seek = arrive(
            sheep_pos,
            sheep_vel,
            target,
            SHEEP_MAX_SPEED,
            SHEEP_MAX_FORCE,
            ARRIVE_SLOW_RADIUS,
        )
        f_flee = flee(sheep_pos, sheep_vel, threat_pos, SHEEP_MAX_SPEED, SHEEP_MAX_FORCE, PANIC_RADIUS)
        sheep_acc = f_seek + FLEE_WEIGHT * f_flee + CONTAINMENT_WEIGHT * containment(
            sheep_pos,
            sheep_vel,
            bounds,
            SHEEP_MAX_SPEED,
            SHEEP_MAX_FORCE,
            CONTAINMENT_LOOK_AHEAD,
            CONTAINMENT_MARGIN,
        )
        sheep_acc = limit_vec(sheep_acc, SHEEP_MAX_FORCE)
        dist_to_threat = np.linalg.norm(sheep_pos - threat_pos)
        is_fleeing = dist_to_threat <= PANIC_RADIUS
        mode_text = "FLIEHEN" if is_fleeing else "SUCHEN"

        sheep_vel = sheep_vel + sheep_acc * dt
        sheep_vel = limit_vec(sheep_vel, SHEEP_MAX_SPEED)
        sheep_pos = sheep_pos + sheep_vel * dt
        clamp_pos(sheep_pos)
        damp_outward_velocity(sheep_pos, sheep_vel)
        speed = np.linalg.norm(sheep_vel)

        sheep_trail.append(to_int_pair(sheep_pos))
        threat_trail.append(to_int_pair(threat_pos))

        screen.fill(BG_COLOR)
        draw_trail(screen, sheep_trail, SHEEP_TRAIL_COLOR)
        draw_trail(screen, threat_trail, DOG_TRAIL_COLOR)
        draw_radius(screen, threat_pos, PANIC_RADIUS)
        pygame.draw.circle(screen, HEAD_COLOR, to_int_pair(target), int(TARGET_RADIUS), 1)
        draw_cross(screen, target, HEAD_COLOR)
        draw_dog(screen, threat_pos, threat_vel)
        draw_sheep(screen, sheep_pos, sheep_vel)

        draw_text(
            screen,
            font,
            [
                "Suchen/Fliehen - Linksklick setzt das Ziel, ESC beendet",
                f"Schaf: {mode_text:8s}  Tempo {speed:3.0f}   Abstand Hund {dist_to_threat:3.0f}   Abstand Ziel {dist_to_target:3.0f}",
            ],
        )

        pygame.display.flip()

        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            running = False

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
