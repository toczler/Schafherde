import sys
from collections import deque
import numpy as np
import pygame

from steuerungsverhalten import containment, evade, limit_vec, prediction_time, pursue, wander
from zeichnen import (
    BG_COLOR,
    DOG_COLOR,
    DOG_TRAIL_COLOR,
    SHEEP_COLOR,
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

PURSUER_MAX_SPEED = 210.0
PURSUER_MAX_FORCE = 290.0
EVADER_MAX_SPEED = 230.0
EVADER_MAX_FORCE = 300.0
LOOK_AHEAD_GAIN = 0.95
PANIC_RADIUS = 180.0

WANDER_WEIGHT = 0.58
SIDE_STEP_WEIGHT = 0.75
EVADE_WEIGHT = 1.45

MARGIN = 18
CONTAINMENT_MARGIN = 90.0
CONTAINMENT_LOOK_AHEAD = 0.75
CONTAINMENT_WEIGHT = 1.15
WANDER_CIRCLE_DISTANCE = 125.0
WANDER_CIRCLE_RADIUS = 70.0
WANDER_ANGLE_CHANGE = 0.42


def clamp_pos(pos: np.ndarray) -> None:
    pos[0] = max(MARGIN, min(WIDTH - MARGIN, pos[0]))
    pos[1] = max(MARGIN, min(HEIGHT - MARGIN, pos[1]))


def damp_outward_velocity(pos: np.ndarray, vel: np.ndarray) -> None:
    if (pos[0] <= MARGIN and vel[0] < 0) or (pos[0] >= WIDTH - MARGIN and vel[0] > 0):
        vel[0] *= 0.15
    if (pos[1] <= MARGIN and vel[1] < 0) or (pos[1] >= HEIGHT - MARGIN and vel[1] > 0):
        vel[1] *= 0.15


def side_step(evader_pos: np.ndarray, pursuer_pos: np.ndarray, target: np.ndarray, max_force: float) -> np.ndarray:
    away = evader_pos - pursuer_pos
    dist = np.linalg.norm(away)
    if dist == 0 or dist > PANIC_RADIUS:
        return np.zeros(2)

    side = np.array([-away[1], away[0]], dtype=float) / dist
    if np.dot(target - evader_pos, side) < np.dot(target - evader_pos, -side):
        side *= -1

    strength = 1.0 - dist / PANIC_RADIUS
    return limit_vec(side * max_force * strength, max_force)


def limit_speed(vel: np.ndarray, vmax: float) -> None:
    speed = np.linalg.norm(vel)
    if speed > vmax and speed > 0:
        vel[:] = vel / speed * vmax


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Schafherde - Verfolgen/Ausweichen (Pygame)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 20)

    pursuer_pos = np.array([90.0, 90.0], dtype=float)
    pursuer_vel = np.array([0.0, 0.0], dtype=float)

    evader_pos = np.array([WIDTH - 160.0, HEIGHT * 0.5], dtype=float)
    evader_vel = np.array([0.0, 0.0], dtype=float)
    wander_angle = 0.0
    wander_target = evader_pos.copy()

    pursuer_trail: deque[tuple[int, int]] = deque(maxlen=TRAIL_LENGTH)
    evader_trail: deque[tuple[int, int]] = deque(maxlen=TRAIL_LENGTH)

    bounds = (0.0, 0.0, float(WIDTH), float(HEIGHT))
    running = True
    while running:
        # Nach einem Ruckler nicht zu weit springen.
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        dist_pe = np.linalg.norm(pursuer_pos - evader_pos)
        evade_active = dist_pe <= PANIC_RADIUS

        # Nur für die Anzeige: die Punkte, die pursue und evade vorhersagen.
        offset = evader_pos - pursuer_pos
        t_pursue = prediction_time(offset, evader_vel, PURSUER_MAX_SPEED, LOOK_AHEAD_GAIN)
        t_evade = prediction_time(-offset, pursuer_vel, EVADER_MAX_SPEED, LOOK_AHEAD_GAIN)
        future_evader = evader_pos + evader_vel * t_pursue
        future_pursuer = pursuer_pos + pursuer_vel * t_evade

        evader_force = evade(
            evader_pos,
            evader_vel,
            pursuer_pos,
            pursuer_vel,
            EVADER_MAX_SPEED,
            EVADER_MAX_FORCE,
            LOOK_AHEAD_GAIN,
            PANIC_RADIUS,
        )
        wander_force, wander_angle, wander_target = wander(
            evader_pos,
            evader_vel,
            wander_angle,
            EVADER_MAX_SPEED,
            EVADER_MAX_FORCE,
            WANDER_CIRCLE_DISTANCE,
            WANDER_CIRCLE_RADIUS,
            WANDER_ANGLE_CHANGE,
            np.random.uniform(-1.0, 1.0),
        )
        evader_containment = containment(
            evader_pos,
            evader_vel,
            bounds,
            EVADER_MAX_SPEED,
            EVADER_MAX_FORCE,
            CONTAINMENT_LOOK_AHEAD,
            CONTAINMENT_MARGIN,
        )
        evader_acc = (
            EVADE_WEIGHT * evader_force
            + WANDER_WEIGHT * wander_force
            + SIDE_STEP_WEIGHT * side_step(evader_pos, pursuer_pos, wander_target, EVADER_MAX_FORCE)
            + CONTAINMENT_WEIGHT * evader_containment
        )
        evader_acc = limit_vec(evader_acc, EVADER_MAX_FORCE)

        pursuer_acc = pursue(
            pursuer_pos,
            pursuer_vel,
            evader_pos,
            evader_vel,
            PURSUER_MAX_SPEED,
            PURSUER_MAX_FORCE,
            LOOK_AHEAD_GAIN,
        )
        pursuer_containment = containment(
            pursuer_pos,
            pursuer_vel,
            bounds,
            PURSUER_MAX_SPEED,
            PURSUER_MAX_FORCE,
            CONTAINMENT_LOOK_AHEAD,
            CONTAINMENT_MARGIN,
        )
        pursuer_acc = limit_vec(pursuer_acc + CONTAINMENT_WEIGHT * pursuer_containment, PURSUER_MAX_FORCE)

        evader_vel = evader_vel + evader_acc * dt
        pursuer_vel = pursuer_vel + pursuer_acc * dt
        limit_speed(evader_vel, EVADER_MAX_SPEED)
        limit_speed(pursuer_vel, PURSUER_MAX_SPEED)

        evader_pos = evader_pos + evader_vel * dt
        pursuer_pos = pursuer_pos + pursuer_vel * dt
        clamp_pos(evader_pos)
        clamp_pos(pursuer_pos)
        damp_outward_velocity(evader_pos, evader_vel)
        damp_outward_velocity(pursuer_pos, pursuer_vel)

        evader_trail.append(to_int_pair(evader_pos))
        pursuer_trail.append(to_int_pair(pursuer_pos))

        screen.fill(BG_COLOR)
        draw_trail(screen, pursuer_trail, DOG_TRAIL_COLOR)
        draw_trail(screen, evader_trail, SHEEP_TRAIL_COLOR)
        draw_radius(screen, pursuer_pos, PANIC_RADIUS)
        draw_cross(screen, future_evader, DOG_COLOR)
        if evade_active:
            draw_cross(screen, future_pursuer, SHEEP_COLOR)
        else:
            pygame.draw.circle(screen, SHEEP_COLOR, to_int_pair(wander_target), 5, 1)
        draw_dog(screen, pursuer_pos, pursuer_vel)
        draw_sheep(screen, evader_pos, evader_vel)

        draw_text(
            screen,
            font,
            [
                "Verfolgen/Ausweichen - ESC beendet",
                f"Schaf: {'AUSWEICHEN' if evade_active else 'WANDERN':10s}  Abstand Hund {dist_pe:3.0f}",
                "Kreuze: orange = dorthin läuft der Hund, weiß = davor flieht das Schaf",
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
