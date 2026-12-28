import math
from typing import Dict, Tuple
from engine import move, get_config, save_data, load_data

CHASER_REPULSION_WEIGHT = 0.5
LOCKON_DISTANCE_THRESHOLD = 0.05
REAR_RUSH_RANK_THRESHOLD = 3


def predict_runner_positions(
    runners: Dict[int, Tuple[float, float]],
    history_t1: Dict[int, Tuple[float, float]],
    history_t2: Dict[int, Tuple[float, float]],
    speed: float,
    turn: int,
) -> Dict[int, Tuple[float, float]]:
    if turn == 0:
        return runners

    predicted = {}
    for rid, (rx, ry) in runners.items():
        if rid not in history_t1:
            predicted[rid] = (rx, ry)
            continue

        p1_x, p1_y = history_t1[rid]
        theta_t1 = math.atan2(ry - p1_y, rx - p1_x)

        if turn == 1:
            target_angle = theta_t1
        else:
            p2_x, p2_y = history_t2[rid]
            theta_t2 = math.atan2(p1_y - p2_y, p1_x - p2_x)
            target_angle = 2 * theta_t1 - theta_t2

        predicted[rid] = (
            rx + math.cos(target_angle) * speed,
            ry + math.sin(target_angle) * speed,
        )

    return predicted


def commander(chasers: dict, runners: dict, turn: int):
    speed = get_config().max_speed
    data = load_data() or {}

    history_t1 = data.get("history_t1", {})
    history_t2 = data.get("history_t2", {})

    predicted_runners = predict_runner_positions(runners, history_t1, history_t2, speed, turn)
    save_data({"history_t1": runners, "history_t2": history_t1})

    chaser_target_info = []
    for cid, (cx, cy) in chasers.items():
        min_d = float("inf")
        target_rx, target_ry = 0.0, 0.0
        for rx, ry in predicted_runners.values():
            d = math.hypot(rx - cx, ry - cy)
            if d < min_d:
                min_d = d
                target_rx, target_ry = rx, ry
        chaser_target_info.append((min_d, cid, cx, cy, target_rx, target_ry))

    chaser_target_info.sort(key=lambda x: x[0])
    is_last_runner = len(runners) == 1

    for rank, (min_d, cid, cx, cy, target_rx, target_ry) in enumerate(chaser_target_info):
        if min_d <= LOCKON_DISTANCE_THRESHOLD:
            dx = target_rx - cx
            dy = target_ry - cy
            dist = math.hypot(dx, dy)
            if dist > 0:
                dx /= dist
                dy /= dist
            move(cid, cx + dx * (speed + 0.1), cy + dy * (speed + 0.1))
            continue

        if is_last_runner and rank >= (REAR_RUSH_RANK_THRESHOLD - 1):
            dx = target_rx - cx
            dy = target_ry - cy
            dist = math.hypot(dx, dy)
            if dist > 0:
                dx /= dist
                dy /= dist
            move(cid, cx + dx * (speed + 0.1), cy + dy * (speed + 0.1))
            continue

        grad_x = 0.0
        grad_y = 0.0

        for rx, ry in predicted_runners.values():
            dx = cx - rx
            dy = cy - ry
            inv_dist2 = 1.0 / (math.hypot(dx, dy) ** 2 + 1e-6)
            grad_x += dx * inv_dist2
            grad_y += dy * inv_dist2

        for other_cid, (ocx, ocy) in chasers.items():
            if other_cid == cid:
                continue
            dx = cx - ocx
            dy = cy - ocy
            inv_dist2 = 1.0 / (math.hypot(dx, dy) ** 2 + 1e-6)
            grad_x -= dx * inv_dist2 * CHASER_REPULSION_WEIGHT
            grad_y -= dy * inv_dist2 * CHASER_REPULSION_WEIGHT

        norm = math.hypot(grad_x, grad_y)
        if norm > 0:
            grad_x /= norm
            grad_y /= norm

        grad_x *= speed + 0.1
        grad_y *= speed + 0.1
        move(cid, cx - grad_x, cy - grad_y)
