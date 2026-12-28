import math
import random

from engine import get_config, load_data, move, save_data

EPSILON = 1e-12
MAX_LOOKAHEAD = 12.0


def unit(dx, dy):
    length = math.hypot(dx, dy)
    if length <= EPSILON:
        return (0.0, 0.0)
    return (dx / length, dy / length)


def advance_toward(start, target, distance):
    """Return the point reached after moving at most ``distance`` toward target."""
    x, y = start
    ux, uy = unit(target[0] - x, target[1] - y)
    return (x + ux * distance, y + uy * distance)


def clip_point(point, config):
    return (
        max(0.0, min(config.field_width, point[0])),
        max(0.0, min(config.field_height, point[1])),
    )


def wall_clearance(point, config):
    x, y = point
    return min(x, y, config.field_width - x, config.field_height - y)


def candidate_directions(count=32):
    return [
        (math.cos(2.0 * math.pi * i / count), math.sin(2.0 * math.pi * i / count))
        for i in range(count)
    ]


def greedy_unique_assignment(agents, targets, cost):
    """Cheap deterministic one-to-one assignment, then reuse targets if needed."""
    if not agents or not targets:
        return {}

    remaining_agents = set(agents)
    remaining_targets = set(targets)
    assignment = {}

    while remaining_agents and remaining_targets:
        _, agent_id, target_id = min(
            (cost(agent_id, target_id), agent_id, target_id)
            for agent_id in remaining_agents
            for target_id in remaining_targets
        )
        assignment[agent_id] = target_id
        remaining_agents.remove(agent_id)
        remaining_targets.remove(target_id)

    for agent_id in sorted(remaining_agents):
        assignment[agent_id] = min(
            targets,
            key=lambda target_id: (cost(agent_id, target_id), target_id),
        )
    return assignment


def _intercept_target(chaser, runner, velocity, config):
    distance = math.hypot(runner[0] - chaser[0], runner[1] - chaser[1])
    lookahead = min(MAX_LOOKAHEAD, distance / max(config.max_speed, 1e-9) * 0.45)
    return clip_point(
        (runner[0] + velocity[0] * lookahead, runner[1] + velocity[1] * lookahead),
        config,
    )


def predict_interceptor_positions(chasers, runners, previous_runners, config):
    """Predict velocity-based interception with deterministic target assignment."""
    velocities = {
        runner_id: (
            position[0] - previous_runners.get(runner_id, position)[0],
            position[1] - previous_runners.get(runner_id, position)[1],
        )
        for runner_id, position in runners.items()
    }

    def target(chaser_id, runner_id):
        return _intercept_target(
            chasers[chaser_id], runners[runner_id], velocities[runner_id], config
        )

    def cost(chaser_id, runner_id):
        tx, ty = target(chaser_id, runner_id)
        cx, cy = chasers[chaser_id]
        return math.hypot(tx - cx, ty - cy)

    assignments = greedy_unique_assignment(chasers, runners, cost)
    predicted = {
        chaser_id: advance_toward(
            position,
            target(chaser_id, assignments[chaser_id]),
            config.max_speed,
        )
        for chaser_id, position in chasers.items()
    }
    return predicted, assignments


BOT_NAME = "taisa Runner"
BAIT_MIN_TURNS = 3
BAIT_MAX_TURNS = 9
SWITCH_TURNS = 3
EARLY_SWITCH_DISTANCE_SCALE = 2.0
WALL_WEIGHT = 0.4
LURE_WEIGHT = 0.4
MIN_SWITCH_ANGLE_DEGREES = 60
DIRECTIONS = candidate_directions(64)
WALL_LOOKAHEAD_TURNS = 3
WALL_ENTER_STEPS = 4
WALL_EXIT_STEPS = 8
# Inward normals for left, right, bottom, top; remember each wall separately.
WALL_NORMALS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def wall_distances(position, config):
    x, y = position
    return (x, config.field_width - x, y, config.field_height - y)


def update_wall_avoidance(position, active, config):
    # Cap thresholds so opposite walls cannot both latch on a small field.
    span = min(config.field_width, config.field_height)
    enter = min(WALL_ENTER_STEPS * config.max_speed, .2 * span)
    leave = min(WALL_EXIT_STEPS * config.max_speed, .4 * span)
    return [i for i, distance in enumerate(wall_distances(position, config))
            if distance <= enter or (i in active and distance < leave)]


def approaching_wall(direction, active):
    return any(sum(a * b for a, b in zip(direction, WALL_NORMALS[i])) < -1e-12
               for i in active)


def clear_horizon(position, direction, config, turns):
    # Do not clip: clipping would hide a collision beyond the field boundary.
    x = position[0] + config.max_speed * turns * direction[0]
    y = position[1] + config.max_speed * turns * direction[1]
    return 0 <= x <= config.field_width and 0 <= y <= config.field_height


def endpoint(position, direction, config, turns=1):
    return clip_point((position[0] + config.max_speed * turns * direction[0],
                       position[1] + config.max_speed * turns * direction[1]), config)


def clear_step(position, direction, config):
    x = position[0] + config.max_speed * direction[0]
    y = position[1] + config.max_speed * direction[1]
    return 0 <= x <= config.field_width and 0 <= y <= config.field_height


def safety(point, chasers):
    return min((math.dist(point, chaser) for chaser in chasers.values()),
               default=float("inf"))


def choose_heading(position, chasers, predicted, config, bait_direction=None,
                   lure=None, prioritize_clearance=False, bait_turns=None,
                   active_walls=()):
    direct = {cid: endpoint(chaser, unit(position[0] - chaser[0],
                                        position[1] - chaser[1]), config)
              for cid, chaser in chasers.items()}
    candidates = []
    for direction in DIRECTIONS:
        if not clear_step(position, direction, config):
            continue
        target = endpoint(position, direction, config)
        clearance = min(safety(target, predicted), safety(target, direct))
        future = endpoint(position, direction, config, max(4, bait_turns or 0))
        score = clearance + WALL_WEIGHT * wall_clearance(future, config)
        if lure is not None:
            score += LURE_WEIGHT * math.dist(future, lure)
        candidates.append((direction, clearance, score))
    if not candidates:
        return (0.0, 0.0)
    safe = [candidate for candidate in candidates
            if candidate[1] > config.capture_distance + .25 * config.max_speed]
    pool = safe or candidates
    if safe:
        # Wall avoidance never removes the only capture-safe alternatives.
        escaping = [candidate for candidate in pool
                    if not approaching_wall(candidate[0], active_walls)
                    and all(sum(a * b for a, b in zip(candidate[0], WALL_NORMALS[i]))
                            > 1e-12 for i in active_walls)]
        if escaping:
            pool = escaping
        if bait_turns is not None:
            sustainable = [candidate for candidate in pool
                           if clear_horizon(position, candidate[0], config, bait_turns)]
            if sustainable:
                pool = sustainable
    if bait_direction is not None and not prioritize_clearance:
        turned = [candidate for candidate in pool
                  if sum(a * b for a, b in zip(candidate[0], bait_direction)) <= math.cos(math.radians(MIN_SWITCH_ANGLE_DEGREES))]
        if turned:
            pool = turned
    # If every option is unsafe, maximize survival clearance, not the feint.
    if prioritize_clearance:
        return max(pool, key=lambda candidate: (candidate[1], candidate[2]))[0]
    return max(pool, key=lambda candidate: candidate[2] if safe else candidate[1])[0]


def commander(chasers, runners, turn):
    config = get_config()
    memory = {} if turn == 0 else (load_data() or {})
    states = memory.setdefault("states", {})
    wall_memory = memory.setdefault("wall_avoidance", {})
    rng = random.Random()
    if "rng_state" in memory:
        rng.setstate(memory["rng_state"])
    else:
        rng.seed(config.seed)
    previous = memory.get("previous_runners", {})
    predicted, _ = (predict_interceptor_positions(chasers, runners, previous, config)
                    if chasers and runners else ({}, {}))
    for rid in list(states):
        if rid not in runners or not chasers:
            del states[rid]
    for rid in list(wall_memory):
        if rid not in runners or not chasers:
            del wall_memory[rid]
    for rid, position in sorted(runners.items()):
        if not chasers:
            continue
        active_walls = update_wall_avoidance(position, wall_memory.get(rid, []), config)
        wall_memory[rid] = active_walls
        nearest_id = min(chasers, key=lambda cid: (math.dist(position, chasers[cid]), cid))
        state = states.get(rid)
        if state is None:
            duration = rng.randint(BAIT_MIN_TURNS, BAIT_MAX_TURNS)
            state = {"phase": "bait", "bait_chaser": nearest_id,
                     "direction": choose_heading(position, chasers, predicted, config,
                                                 bait_turns=duration, active_walls=active_walls),
                     "turns_left": duration}
            states[rid] = state
        else:
            bait_id = state.get("bait_chaser", nearest_id)
            # A tie does not invalidate the original bait target.
            threat_changed = bait_id not in chasers or (
                math.dist(position, chasers[nearest_id]) + 1e-12
                < math.dist(position, chasers[bait_id]))
            direction = state["direction"]
            blocked = (not clear_horizon(position, direction, config,
                        min(WALL_LOOKAHEAD_TURNS, max(1, state["turns_left"])))
                       or approaching_wall(direction, active_walls))
            danger = safety(position, chasers) <= EARLY_SWITCH_DISTANCE_SCALE * (
                config.capture_distance + 3 * config.max_speed)
            unsafe = safety(endpoint(position, direction, config), predicted) <= (
                EARLY_SWITCH_DISTANCE_SCALE * (config.capture_distance + .25 * config.max_speed))
            if threat_changed:
                # A different nearest chaser starts its own bait immediately,
                # even if it interrupts an ongoing switch.
                duration = rng.randint(BAIT_MIN_TURNS, BAIT_MAX_TURNS)
                state = {"phase": "bait", "bait_chaser": nearest_id,
                         "direction": choose_heading(
                             position, chasers, predicted, config,
                             prioritize_clearance=True, bait_turns=duration,
                             active_walls=active_walls),
                         "turns_left": duration}
                states[rid] = state
            elif state["phase"] == "bait" and (
                    state["turns_left"] == 0 or blocked or danger or unsafe):
                bait_distance = math.dist(position, chasers[bait_id])
                lookahead = min(12.0, bait_distance / max(config.max_speed, 1e-9) * .45)
                state.update(phase="switch", bait_chaser=bait_id,
                             lure=endpoint(position, direction, config, lookahead),
                             bait_direction=direction, turns_left=SWITCH_TURNS)
            elif state["phase"] == "switch" and state["turns_left"] == 0:
                duration = rng.randint(BAIT_MIN_TURNS, BAIT_MAX_TURNS)
                state = {"phase": "bait", "bait_chaser": nearest_id,
                         "direction": choose_heading(position, chasers, predicted, config,
                                                     bait_turns=duration, active_walls=active_walls),
                         "turns_left": duration}
                states[rid] = state

        if state["phase"] == "switch":
            # React to the pursuer's updated forecast on all three switch turns.
            state["direction"] = choose_heading(
                position, chasers, predicted, config,
                state["bait_direction"], state["lure"], active_walls=active_walls)

        move(rid, *endpoint(position, state["direction"], config))
        state["turns_left"] -= 1

    memory["previous_runners"] = dict(runners)
    memory["rng_state"] = rng.getstate()
    save_data(memory)
