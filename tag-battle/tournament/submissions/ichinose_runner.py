import math
from engine import move, get_config

WALL_REPULSION_K = 45.0
RUNNER_REPULSION_WEIGHT = 0.025


def commander(chasers: dict, runners: dict, turn: int):
    speed = get_config().max_speed

    for rid, (rx, ry) in runners.items():
        grad_x = (rx - 0.5) * WALL_REPULSION_K
        grad_y = (ry - 0.5) * WALL_REPULSION_K

        for cx, cy in chasers.values():
            dx = rx - cx
            dy = ry - cy
            inv_dist2 = 1.0 / (math.hypot(dx, dy) ** 2 + 1e-6)
            grad_x -= dx * inv_dist2
            grad_y -= dy * inv_dist2

        for other_rid, (orx, ory) in runners.items():
            if other_rid == rid:
                continue
            dx = rx - orx
            dy = ry - ory
            inv_dist2 = 1.0 / (math.hypot(dx, dy) ** 2 + 1e-6)
            grad_x -= dx * inv_dist2 * RUNNER_REPULSION_WEIGHT
            grad_y -= dy * inv_dist2 * RUNNER_REPULSION_WEIGHT

        normalization_factor = math.hypot(grad_x, grad_y)
        if normalization_factor > 0:
            grad_x /= normalization_factor
            grad_y /= normalization_factor

        grad_x *= speed + 1e-6
        grad_y *= speed + 1e-6
        move(rid, rx - grad_x, ry - grad_y)
