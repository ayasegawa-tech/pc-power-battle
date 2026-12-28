import math

from engine import get_config, load_data, move, save_data

BOT_NAME = "taisa Chaser"
MAX_LOOKAHEAD = 4.0
SEPARATION_FULL_DISTANCE_SPEEDS = 2.0
SEPARATION_ZERO_DISTANCE_SPEEDS = 4.0
SEPARATION_SPEED_RATIO = 0.6
CURRENT_DIRECTION_WEIGHT = 0.0
ASSIGNMENT_MODE = "unique"
LOCK_ASSIGNMENTS = True


def clip_point(point, config):
    return (
        max(0.0, min(config.field_width, point[0])),
        max(0.0, min(config.field_height, point[1])),
    )


def grouped_assignment(agents, targets, cost, previous):
    """Keep pursuit groups until capture, then minimize total travel cost.

    Modes: unique (distinct targets first), 221, 23, or all. LOCK_ASSIGNMENTS
    keeps a valid assignment until capture or a change in team size.
    """
    if not agents or not targets:
        return {}
    ids = sorted(agents)
    runner_ids = sorted(targets)
    if ASSIGNMENT_MODE == "unique":
        if (LOCK_ASSIGNMENTS and set(previous) == set(ids)
                and set(previous.values()) <= set(targets)
                and len(set(previous.values())) == min(len(ids), len(runner_ids))):
            return dict(previous)
        remaining_agents, remaining_targets = set(ids), set(runner_ids)
        assignment = {}
        while remaining_agents and remaining_targets:
            _, cid, rid = min((cost(cid, rid), cid, rid)
                             for cid in remaining_agents for rid in remaining_targets)
            assignment[cid] = rid
            remaining_agents.remove(cid)
            remaining_targets.remove(rid)
        for cid in sorted(remaining_agents):
            assignment[cid] = min(runner_ids, key=lambda rid: (cost(cid, rid), rid))
        return assignment
    if ASSIGNMENT_MODE not in ("221", "23", "all"):
        raise ValueError(f"Unknown assignment mode: {ASSIGNMENT_MODE}")
    two_groups = ASSIGNMENT_MODE != "all" and len(ids) >= 4 and len(runner_ids) >= 2
    three_groups = ASSIGNMENT_MODE == "221" and len(ids) == 5 and len(runner_ids) >= 3
    expected = ([1, 2, 2] if three_groups else
                sorted((len(ids) // 2, len(ids) - len(ids) // 2)) if two_groups else [len(ids)])
    selected = set(previous.values())
    counts = sorted(list(previous.values()).count(rid) for rid in selected)
    if LOCK_ASSIGNMENTS and set(previous) == set(ids) and selected <= set(targets) and counts == expected:
        return dict(previous)

    costs = {(cid, rid): cost(cid, rid) for cid in ids for rid in runner_ids}
    if not two_groups:
        rid = min(runner_ids, key=lambda rid: (sum(costs[cid, rid] for cid in ids), rid))
        return {cid: rid for cid in ids}

    # At the standard five-chaser size, there are only ten two-member subsets.
    subsets = [mask for mask in range(1 << len(ids)) if mask.bit_count() == len(ids) // 2]
    if three_groups:
        best = None
        partitions = [(a, b) for a in subsets for b in subsets if not a & b]
        for first in runner_ids:
            for second in runner_ids:
                if first >= second:
                    continue
                for solo in runner_ids:
                    if solo in (first, second):
                        continue
                    for a, b in partitions:
                        total = sum(costs[cid, first if a & (1 << index) else
                                          second if b & (1 << index) else solo]
                                    for index, cid in enumerate(ids))
                        candidate = (total, first, second, solo, a, b)
                        if best is None or candidate < best:
                            best = candidate
        _, first, second, solo, a, b = best
        return {cid: first if a & (1 << index) else second if b & (1 << index) else solo
                for index, cid in enumerate(ids)}

    best = None
    for first in runner_ids:
        for second in runner_ids:
            if first == second:
                continue
            for mask in subsets:
                total = sum(costs[cid, first if mask & (1 << index) else second]
                            for index, cid in enumerate(ids))
                candidate = (total, first, second, mask)
                if best is None or candidate < best:
                    best = candidate
    _, first, second, mask = best
    return {cid: first if mask & (1 << index) else second
            for index, cid in enumerate(ids)}


def update_motion_history(runners, memory):
    """Keep three observed velocities and the last two accelerations per runner."""
    previous = memory.get("previous_runners", {})
    old_velocities = memory.get("velocity_history", {})
    old_accelerations = memory.get("acceleration_history", {})
    velocities = {}
    accelerations = {}
    for rid, position in runners.items():
        velocity_history = []
        acceleration_history = []
        if rid in previous:
            velocity_history = list(old_velocities.get(rid, []))
            acceleration_history = list(old_accelerations.get(rid, []))
            velocity = tuple(position[i] - previous[rid][i] for i in range(2))
            if velocity_history:
                acceleration = tuple(velocity[i] - velocity_history[-1][i]
                                     for i in range(2))
                acceleration_history.append(acceleration)
            velocity_history.append(velocity)
        velocities[rid] = velocity_history[-3:]
        accelerations[rid] = acceleration_history[-2:]
    memory["previous_runners"] = dict(runners)
    memory["velocity_history"] = velocities
    memory["acceleration_history"] = accelerations


def predict_acceleration(history):
    """Linearly extrapolate each axis only while both observations share a sign."""
    if len(history) < 2:
        return (0.0, 0.0)
    a1, a2 = history[-2:]
    prediction = []
    for previous, latest in zip(a1, a2):
        if previous > 0.0 and latest > 0.0:
            prediction.append(max(0.0, 2.0 * latest - previous))
        elif previous < 0.0 and latest < 0.0:
            prediction.append(min(0.0, 2.0 * latest - previous))
        else:
            prediction.append(0.0)
    return tuple(prediction)


def predict_position(runner, velocities, accelerations, lookahead, config):
    velocity = velocities[-1] if velocities else (0.0, 0.0)
    acceleration = predict_acceleration(accelerations)
    # Hold the predicted next acceleration over the interception horizon.
    # v_next = v + a; p_next = p + v_next. Summing these discrete steps gives
    # p(t) = p + v*t + a*t*(t+1)/2, also used for fractional lookahead.
    return clip_point(tuple(runner[i] + velocity[i] * lookahead
                            + acceleration[i] * lookahead * (lookahead + 1.0) / 2.0
                            for i in range(2)), config)


def intercept_point(position, runner, velocities, accelerations, config):
    lookahead = min(MAX_LOOKAHEAD,
                    math.dist(position, runner) / max(config.max_speed, 1e-9) * 0.45)
    return predict_position(runner, velocities, accelerations, lookahead, config)


def movement_endpoint(position, target, config):
    """Apply the engine's speed limit, then field boundary clipping."""
    dx, dy = target[0] - position[0], target[1] - position[1]
    distance = math.hypot(dx, dy)
    scale = min(1.0, config.max_speed / distance) if distance else 0.0
    return clip_point((position[0] + dx * scale, position[1] + dy * scale), config)


def pursuit_target(position, runner, predicted, config):
    """Blend unit headings toward the current and predicted runner positions."""
    current_distance = math.dist(position, runner)
    if current_distance <= 1e-12:
        return position
    current = tuple((runner[i] - position[i]) / current_distance for i in range(2))
    predicted_distance = math.dist(position, predicted)
    forecast = (tuple((predicted[i] - position[i]) / predicted_distance for i in range(2))
                if predicted_distance > 1e-12 else current)
    direction = tuple(CURRENT_DIRECTION_WEIGHT * current[i]
                      + (1.0 - CURRENT_DIRECTION_WEIGHT) * forecast[i] for i in range(2))
    length = math.hypot(*direction)
    if length <= 1e-12:
        direction, length = current, 1.0
    step = min(config.max_speed, current_distance)
    return clip_point(tuple(position[i] + step * direction[i] / length
                            for i in range(2)), config)


def separation_weight(distance, config):
    """Fade linearly between the configured full-strength and zero distances."""
    full = config.max_speed * SEPARATION_FULL_DISTANCE_SPEEDS
    zero = config.max_speed * SEPARATION_ZERO_DISTANCE_SPEEDS
    if zero <= full:
        return 0.0
    return max(0.0, min(1.0, (zero - distance) / (zero - full)))


def separate_targets(chasers, targets, predicted_runners, config):
    """Add opposite lateral velocities for pairs that stay close without capture.

    All pairs use the original planned moves so iteration order does not change
    eligibility. The shared perpendicular is based on the pair's mean heading.
    """
    if SEPARATION_SPEED_RATIO <= 0.0:
        return dict(targets)
    endpoints = {cid: movement_endpoint(chasers[cid], target, config)
                 for cid, target in targets.items()}
    velocities = {cid: tuple(endpoints[cid][i] - chasers[cid][i] for i in range(2))
                  for cid in targets}
    capturing = {cid for cid, endpoint in endpoints.items()
                 if any(math.dist(endpoint, runner) <= config.capture_distance
                        for runner in predicted_runners.values())}
    lateral_speed = config.max_speed * SEPARATION_SPEED_RATIO
    corrections = {cid: [0.0, 0.0] for cid in targets}
    ids = sorted(targets)
    for index, first in enumerate(ids):
        for second in ids[index + 1:]:
            if first in capturing or second in capturing:
                continue
            weight = min(
                separation_weight(math.dist(chasers[first], chasers[second]), config),
                separation_weight(math.dist(endpoints[first], endpoints[second]), config),
            )
            if weight <= 0.0:
                continue
            vx = velocities[first][0] + velocities[second][0]
            vy = velocities[first][1] + velocities[second][1]
            if math.hypot(vx, vy) <= 1e-12:
                vx, vy = velocities[first]
            length = math.hypot(vx, vy)
            # Stationary pairs use a fixed heading; sorted IDs break exact ties.
            nx, ny = (-vy / length, vx / length) if length > 1e-12 else (0.0, 1.0)
            delta = tuple(endpoints[first][i] - endpoints[second][i] for i in range(2))
            sign = -1.0 if delta[0] * nx + delta[1] * ny < 0.0 else 1.0
            for cid, direction in ((first, sign), (second, -sign)):
                corrections[cid][0] += direction * nx * lateral_speed * weight
                corrections[cid][1] += direction * ny * lateral_speed * weight

    result = dict(targets)
    for cid, (dx, dy) in corrections.items():
        length = math.hypot(dx, dy)
        if length <= 1e-12:
            continue
        # Bound the combined correction when a chaser belongs to several pairs.
        scale = min(1.0, lateral_speed / length)
        proposed = (endpoints[cid][0] + dx * scale, endpoints[cid][1] + dy * scale)
        result[cid] = movement_endpoint(chasers[cid], proposed, config)
    return result


def heuristic(chaser_id, position, chasers, runners, turn, config, memory):
    rid = memory["assignments"].get(chaser_id)
    if rid is None:
        return None
    predicted = intercept_point(position, runners[rid], memory["velocity_history"][rid],
                                memory["acceleration_history"][rid], config)
    return pursuit_target(position, runners[rid], predicted, config)


def commander(chasers, runners, turn):
    config = get_config()
    memory = (load_data() or {}) if turn else {}
    update_motion_history(runners, memory)

    def cost(cid, rid):
        target = intercept_point(chasers[cid], runners[rid],
                                 memory["velocity_history"][rid],
                                 memory["acceleration_history"][rid], config)
        return math.dist(chasers[cid], target)

    memory["assignments"] = grouped_assignment(
        chasers, runners, cost, memory.get("assignments", {}))
    targets = {}
    for cid, position in sorted(chasers.items()):
        target = heuristic(cid, position, chasers, runners, turn, config, memory)
        if target is not None:
            targets[cid] = target
    predicted_runners = {
        rid: movement_endpoint(position, predict_position(
            position, memory["velocity_history"][rid],
            memory["acceleration_history"][rid], 1.0, config), config)
        for rid, position in runners.items()
    }
    for cid, target in separate_targets(chasers, targets, predicted_runners, config).items():
        move(cid, *target)
    save_data(memory)
