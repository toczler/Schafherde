"""Steering Behaviors nach Craig Reynolds, "Steering Behaviors For Autonomous Characters" (GDC 1999).

Jede Funktion liefert eine Steuerkraft (gewünschte minus aktuelle Geschwindigkeit),
begrenzt auf max_force. Die Masse ist 1, Kraft und Beschleunigung sind also gleich.
"""

from dataclasses import dataclass

import numpy as np


def limit_vec(v: np.ndarray, vmax: float) -> np.ndarray:
    n = np.linalg.norm(v)
    if n == 0 or n <= vmax:
        return v
    return v / n * vmax


def heading(vel: np.ndarray) -> np.ndarray:
    """Blickrichtung als Einheitsvektor, im Stand (1, 0)."""
    speed = np.linalg.norm(vel)
    return vel / speed if speed > 0 else np.array([1.0, 0.0])


def seek(pos: np.ndarray, vel: np.ndarray, target: np.ndarray, max_speed: float, max_force: float) -> np.ndarray:
    desired = target - pos
    dist = np.linalg.norm(desired)
    if dist == 0:
        return np.zeros(2)
    desired = desired / dist * max_speed
    steer = desired - vel
    return limit_vec(steer, max_force)


def arrive(
    pos: np.ndarray,
    vel: np.ndarray,
    target: np.ndarray,
    max_speed: float,
    max_force: float,
    slow_radius: float,
) -> np.ndarray:
    to_target = target - pos
    dist = np.linalg.norm(to_target)
    if dist == 0:
        # Am Ziel ist die gewünschte Geschwindigkeit 0, also bremsen.
        return limit_vec(-vel, max_force)
    desired_dir = to_target / dist
    speed = max_speed if dist >= slow_radius else max_speed * (dist / slow_radius)
    desired = desired_dir * speed
    steer = desired - vel
    return limit_vec(steer, max_force)


def flee(pos: np.ndarray, vel: np.ndarray, threat: np.ndarray, max_speed: float, max_force: float, panic_radius: float) -> np.ndarray:
    away = pos - threat
    dist = np.linalg.norm(away)
    if dist > panic_radius:
        return np.zeros(2)
    # Genau auf der Bedrohung gibt es kein "weg von": dann in Laufrichtung fliehen.
    away_dir = away / dist if dist > 0 else heading(vel)
    desired = away_dir * max_speed
    steer = desired - vel
    return limit_vec(steer, max_force)


def prediction_time(offset: np.ndarray, other_vel: np.ndarray, max_speed: float, look_ahead_gain: float) -> float:
    """Vorhersagezeit T = c * Abstand (Reynolds), hier mit c = look_ahead_gain / max_speed.

    offset zeigt vom eigenen Agenten zum anderen. Kommt der andere entgegen, wird T auf
    die Zeit bis zum Treffen gekürzt. Sonst läge der vorhergesagte Punkt hinter dem
    eigenen Agenten, und er würde in die falsche Richtung steuern.
    """
    dist = np.linalg.norm(offset)
    t = look_ahead_gain * dist / (max_speed + 1e-9)
    if dist > 0:
        closing_speed = -np.dot(other_vel, offset) / dist
        if closing_speed > 0:
            t = min(t, dist / (closing_speed + max_speed))
    return t


def pursue(
    pursuer_pos: np.ndarray,
    pursuer_vel: np.ndarray,
    target_pos: np.ndarray,
    target_vel: np.ndarray,
    max_speed: float,
    max_force: float,
    look_ahead_gain: float,
) -> np.ndarray:
    t = prediction_time(target_pos - pursuer_pos, target_vel, max_speed, look_ahead_gain)
    future_target = target_pos + target_vel * t
    return seek(pursuer_pos, pursuer_vel, future_target, max_speed, max_force)


def evade(
    evader_pos: np.ndarray,
    evader_vel: np.ndarray,
    pursuer_pos: np.ndarray,
    pursuer_vel: np.ndarray,
    max_speed: float,
    max_force: float,
    look_ahead_gain: float,
    panic_radius: float,
) -> np.ndarray:
    to_pursuer = pursuer_pos - evader_pos
    if np.linalg.norm(to_pursuer) > panic_radius:
        return np.zeros(2)
    t = prediction_time(to_pursuer, pursuer_vel, max_speed, look_ahead_gain)
    future_pursuer = pursuer_pos + pursuer_vel * t
    # Der Radius gilt für den echten Abstand (oben), nicht noch einmal für die Vorhersage.
    return flee(evader_pos, evader_vel, future_pursuer, max_speed, max_force, np.inf)


def wander(
    pos: np.ndarray,
    vel: np.ndarray,
    wander_angle: float,
    max_speed: float,
    max_force: float,
    circle_distance: float,
    circle_radius: float,
    angle_change: float,
    random_delta: float,
) -> tuple[np.ndarray, float, np.ndarray]:
    """Zielpunkt auf einem Kreis vor dem Agenten. wander_angle zählt ab der Blickrichtung."""
    forward = heading(vel)
    side = np.array([-forward[1], forward[0]])

    wander_angle += np.clip(random_delta, -1.0, 1.0) * angle_change
    circle_center = pos + forward * circle_distance
    displacement = (np.cos(wander_angle) * forward + np.sin(wander_angle) * side) * circle_radius
    target = circle_center + displacement
    return seek(pos, vel, target, max_speed, max_force), wander_angle, target


def containment(
    pos: np.ndarray,
    vel: np.ndarray,
    bounds: tuple[float, float, float, float],
    max_speed: float,
    max_force: float,
    look_ahead_time: float,
    margin: float,
) -> np.ndarray:
    min_x, min_y, max_x, max_y = bounds
    future_pos = pos + vel * look_ahead_time

    inside_x = min_x + margin <= future_pos[0] <= max_x - margin
    inside_y = min_y + margin <= future_pos[1] <= max_y - margin
    if inside_x and inside_y:
        return np.zeros(2)

    target = np.array(
        [
            np.clip(future_pos[0], min_x + margin, max_x - margin),
            np.clip(future_pos[1], min_y + margin, max_y - margin),
        ],
        dtype=float,
    )
    center = np.array([(min_x + max_x) * 0.5, (min_y + max_y) * 0.5])
    if np.allclose(target, future_pos):
        target = center
    else:
        target = target + limit_vec(center - target, margin)
    return seek(pos, vel, target, max_speed, max_force)


def neighbors(pos: np.ndarray, vel: np.ndarray, others_pos: np.ndarray, radius: float, view_angle: float = 2 * np.pi) -> np.ndarray:
    """Maske der Nachbarn: näher als radius und im Sichtfeld view_angle um die Blickrichtung.

    others_pos hat die Form (n, 2) und enthält den eigenen Agenten nicht.
    """
    offset = others_pos - pos
    dist = np.linalg.norm(offset, axis=1)
    mask = dist < radius
    if view_angle < 2 * np.pi:
        mask &= offset @ heading(vel) >= dist * np.cos(view_angle / 2)
    return mask


def separation(pos: np.ndarray, vel: np.ndarray, others_pos: np.ndarray, max_speed: float, max_force: float) -> np.ndarray:
    """Abstand halten: weg von den Nachbarn, nahe zählen mehr (Gewicht 1/r)."""
    away = pos - others_pos
    dist = np.linalg.norm(away, axis=1)
    ok = dist > 0  # Deckungsgleiche Nachbarn geben keine Richtung vor.
    push = (away[ok] / dist[ok, None] ** 2).sum(axis=0)
    strength = np.linalg.norm(push)
    if strength < 1e-9:
        return np.zeros(2)
    return limit_vec(push / strength * max_speed - vel, max_force)


def alignment(vel: np.ndarray, others_vel: np.ndarray, max_speed: float, max_force: float) -> np.ndarray:
    """Ausrichten: in die mittlere Blickrichtung der Nachbarn laufen."""
    speed = np.linalg.norm(others_vel, axis=1)
    ok = speed > 0
    direction = (others_vel[ok] / speed[ok, None]).sum(axis=0)
    strength = np.linalg.norm(direction)
    if strength < 1e-9:
        return np.zeros(2)
    return limit_vec(direction / strength * max_speed - vel, max_force)


def cohesion(pos: np.ndarray, vel: np.ndarray, others_pos: np.ndarray, max_speed: float, max_force: float) -> np.ndarray:
    """Zusammenbleiben: seek zum Mittelpunkt der Nachbarn."""
    if len(others_pos) == 0:
        return np.zeros(2)
    return seek(pos, vel, others_pos.mean(axis=0), max_speed, max_force)


@dataclass
class HerdParams:
    """Werte der Herde in Pixeln und Sekunden, für pygame_herde.py und simulation_herde."""

    max_speed: float = 90.0
    max_force: float = 150.0
    separation_radius: float = 30.0
    alignment_radius: float = 80.0
    cohesion_radius: float = 110.0
    view_angle: float = np.radians(300)
    separation_weight: float = 1.5
    alignment_weight: float = 1.0
    cohesion_weight: float = 0.8
    dog_radius: float = 150.0
    flee_weight: float = 2.5
    containment_weight: float = 2.0
    containment_look_ahead: float = 0.75
    containment_margin: float = 90.0


def herd_forces(pos: np.ndarray, vel: np.ndarray, dog_pos: np.ndarray, bounds: tuple[float, float, float, float], p: HerdParams) -> np.ndarray:
    """Steuerkräfte aller Schafe, Form (n, 2)."""
    forces = np.zeros_like(pos)
    for i in range(len(pos)):
        others = np.arange(len(pos)) != i
        o_pos, o_vel = pos[others], vel[others]
        x, v = pos[i], vel[i]
        # Abstand halten auch nach hinten, sonst drängeln sich die Schafe.
        near = neighbors(x, v, o_pos, p.separation_radius)
        seen_a = neighbors(x, v, o_pos, p.alignment_radius, p.view_angle)
        seen_c = neighbors(x, v, o_pos, p.cohesion_radius, p.view_angle)
        force = (
            p.separation_weight * separation(x, v, o_pos[near], p.max_speed, p.max_force)
            + p.alignment_weight * alignment(v, o_vel[seen_a], p.max_speed, p.max_force)
            + p.cohesion_weight * cohesion(x, v, o_pos[seen_c], p.max_speed, p.max_force)
            + p.flee_weight * flee(x, v, dog_pos, p.max_speed, p.max_force, p.dog_radius)
            + p.containment_weight
            * containment(x, v, bounds, p.max_speed, p.max_force, p.containment_look_ahead, p.containment_margin)
        )
        forces[i] = limit_vec(force, p.max_force)
    return forces


def step(pos: np.ndarray, vel: np.ndarray, force: np.ndarray, dt: float, max_speed: float):
    vel = vel + force * dt
    vel = limit_vec(vel, max_speed)
    pos = pos + vel * dt
    return pos, vel


def simulation_suchen_fliehen(steps=750, dt=0.1):
    sheep_pos = np.array([20.0, 20.0])
    sheep_vel = np.array([0.0, 0.0])
    target = np.array([80.0, 80.0])

    threat_pos = np.array([60.0, 60.0])

    max_speed = 2.5
    max_force = 1.2
    panic_radius = 25.0
    slow_radius = 10.0

    sheep_hist = [sheep_pos.copy()]
    threat_hist = [threat_pos.copy()]

    for i in range(steps):
        # Die Bedrohung bewegt sich langsam diagonal.
        threat_pos = threat_pos + np.array([-0.08, -0.04])

        f_arrive = arrive(sheep_pos, sheep_vel, target, max_speed, max_force, slow_radius)
        f_flee = flee(sheep_pos, sheep_vel, threat_pos, max_speed, max_force, panic_radius)
        force = limit_vec(f_arrive + 1.6 * f_flee, max_force)

        sheep_pos, sheep_vel = step(sheep_pos, sheep_vel, force, dt, max_speed)

        sheep_hist.append(sheep_pos.copy())
        threat_hist.append(threat_pos.copy())

    return np.array(sheep_hist), np.array(threat_hist), target


def simulation_verfolgen_ausweichen(steps=600, dt=0.1, seed=1):
    rng = np.random.default_rng(seed)
    pursuer_pos = np.array([10.0, 10.0])
    pursuer_vel = np.array([0.0, 0.0])

    evader_pos = np.array([70.0, 50.0])
    evader_vel = np.array([0.0, 0.0])

    p_speed, p_force = 2.7, 1.1
    e_speed, e_force = 2.9, 1.2
    look_ahead_gain = 0.9
    panic_radius = 35.0
    bounds = (0.0, 0.0, 100.0, 100.0)
    containment_margin = 10.0
    containment_look_ahead = 1.0
    wander_angle = 0.0

    pursuer_hist = [pursuer_pos.copy()]
    evader_hist = [evader_pos.copy()]

    for i in range(steps):
        f_evade = evade(
            evader_pos,
            evader_vel,
            pursuer_pos,
            pursuer_vel,
            e_speed,
            e_force,
            look_ahead_gain,
            panic_radius,
        )
        f_wander, wander_angle, _ = wander(
            evader_pos,
            evader_vel,
            wander_angle,
            e_speed,
            e_force,
            circle_distance=8.0,
            circle_radius=5.0,
            angle_change=0.25,
            random_delta=rng.uniform(-1.0, 1.0),
        )
        f_contain_evader = containment(
            evader_pos,
            evader_vel,
            bounds,
            e_speed,
            e_force,
            containment_look_ahead,
            containment_margin,
        )
        evader_force = 1.4 * f_evade + 0.45 * f_wander + 1.1 * f_contain_evader

        pursuer_force = pursue(
            pursuer_pos,
            pursuer_vel,
            evader_pos,
            evader_vel,
            p_speed,
            p_force,
            look_ahead_gain,
        )
        pursuer_force = pursuer_force + 1.1 * containment(
            pursuer_pos,
            pursuer_vel,
            bounds,
            p_speed,
            p_force,
            containment_look_ahead,
            containment_margin,
        )

        evader_pos, evader_vel = step(evader_pos, evader_vel, limit_vec(evader_force, e_force), dt, e_speed)
        pursuer_pos, pursuer_vel = step(pursuer_pos, pursuer_vel, limit_vec(pursuer_force, p_force), dt, p_speed)
        evader_pos = np.clip(evader_pos, [bounds[0], bounds[1]], [bounds[2], bounds[3]])
        pursuer_pos = np.clip(pursuer_pos, [bounds[0], bounds[1]], [bounds[2], bounds[3]])

        pursuer_hist.append(pursuer_pos.copy())
        evader_hist.append(evader_pos.copy())

    return np.array(pursuer_hist), np.array(evader_hist)


def simulation_herde(steps=1200, dt=1 / 30, n=30, seed=1, params=None):
    """Herde aus n Schafen, ein Hund läuft nacheinander feste Punkte an."""
    p = params or HerdParams()
    rng = np.random.default_rng(seed)
    bounds = (0.0, 0.0, 960.0, 700.0)
    pos = rng.uniform([250, 180], [710, 520], (n, 2))
    vel = rng.uniform(-40, 40, (n, 2))

    waypoints = np.array([[850.0, 600.0], [850.0, 100.0], [110.0, 100.0], [110.0, 600.0], [480.0, 350.0]])
    dog_pos, dog_vel, goal = np.array([60.0, 350.0]), np.zeros(2), 0

    herd_hist, dog_hist = [pos.copy()], [dog_pos.copy()]
    for _ in range(steps):
        if np.linalg.norm(waypoints[goal] - dog_pos) < 30:
            goal = (goal + 1) % len(waypoints)
        dog_force = arrive(dog_pos, dog_vel, waypoints[goal], 110.0, 200.0, 60.0)

        forces = herd_forces(pos, vel, dog_pos, bounds, p)
        for i in range(n):
            pos[i], vel[i] = step(pos[i], vel[i], forces[i], dt, p.max_speed)
        dog_pos, dog_vel = step(dog_pos, dog_vel, dog_force, dt, 110.0)

        herd_hist.append(pos.copy())
        dog_hist.append(dog_pos.copy())

    return np.array(herd_hist), np.array(dog_hist)
