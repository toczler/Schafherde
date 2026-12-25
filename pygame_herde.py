import sys
import numpy as np
import pygame

from steuerungsverhalten import HerdParams, arrive, heading, herd_forces, limit_vec, step

WIDTH, HEIGHT = 960, 700
FPS = 60
SHEEP_COUNT = 30

BG_COLOR = (24, 110, 40)
SHEEP_COLOR = (240, 240, 240)
HEAD_COLOR = (40, 40, 40)
DOG_COLOR = (230, 140, 50)
RADIUS_COLOR = (90, 150, 90)
INFO_COLOR = (250, 250, 250)

DOG_MAX_SPEED = 240.0
DOG_MAX_FORCE = 700.0
DOG_SLOW_RADIUS = 80.0

# Taste, Name, Gewicht in HerdParams
RULES = [
    (pygame.K_1, "Abstand", "separation_weight"),
    (pygame.K_2, "Ausrichtung", "alignment_weight"),
    (pygame.K_3, "Zusammenhalt", "cohesion_weight"),
]


def new_herd(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    pos = rng.uniform([250, 180], [WIDTH - 250, HEIGHT - 180], (SHEEP_COUNT, 2))
    vel = rng.uniform(-40, 40, (SHEEP_COUNT, 2))
    return pos, vel


def to_int_pair(v: np.ndarray) -> tuple[int, int]:
    return int(v[0]), int(v[1])


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Schafherde - Herde und Hund (Pygame)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 20)

    rng = np.random.default_rng()
    params = HerdParams()
    defaults = HerdParams()
    bounds = (0.0, 0.0, float(WIDTH), float(HEIGHT))
    lowest, highest = np.array([8.0, 8.0]), np.array([WIDTH - 8.0, HEIGHT - 8.0])

    sheep_pos, sheep_vel = new_herd(rng)
    dog_pos = np.array([60.0, HEIGHT - 60.0])
    dog_vel = np.zeros(2)
    dog_target = dog_pos.copy()

    running = True
    while running:
        # Nach einem Ruckler nicht zu weit springen.
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEMOTION:
                dog_target = np.array(event.pos, dtype=float)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    sheep_pos, sheep_vel = new_herd(rng)
                for key, _, weight in RULES:
                    if event.key == key:
                        setattr(params, weight, 0.0 if getattr(params, weight) else getattr(defaults, weight))

        dog_force = arrive(dog_pos, dog_vel, dog_target, DOG_MAX_SPEED, DOG_MAX_FORCE, DOG_SLOW_RADIUS)
        dog_pos, dog_vel = step(dog_pos, dog_vel, dog_force, dt, DOG_MAX_SPEED)

        forces = herd_forces(sheep_pos, sheep_vel, dog_pos, bounds, params)
        for i in range(SHEEP_COUNT):
            sheep_vel[i] = limit_vec(sheep_vel[i] + forces[i] * dt, params.max_speed)
        sheep_pos = np.clip(sheep_pos + sheep_vel * dt, lowest, highest)

        screen.fill(BG_COLOR)
        pygame.draw.circle(screen, RADIUS_COLOR, to_int_pair(dog_pos), int(params.dog_radius), 1)
        for x, v in zip(sheep_pos, sheep_vel):
            pygame.draw.circle(screen, SHEEP_COLOR, to_int_pair(x), 9)
            pygame.draw.circle(screen, HEAD_COLOR, to_int_pair(x + heading(v) * 9), 4)
        pygame.draw.circle(screen, DOG_COLOR, to_int_pair(dog_pos), 10)

        rules = "   ".join(f"{n + 1} {name}: {'an' if getattr(params, weight) else 'aus'}" for n, (_, name, weight) in enumerate(RULES))
        lines = ["Herde - Maus führt den Hund, Leertaste neue Herde, ESC beendet", rules]
        for n, text in enumerate(lines):
            screen.blit(font.render(text, True, INFO_COLOR), (16, 14 + 26 * n))

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
