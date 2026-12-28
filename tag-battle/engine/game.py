"""Core simulation engine for Tag Battle."""

import math
import random
import copy
from typing import Dict, Tuple, List, Optional, Any, Callable
from .config import GameConfig
from .state import GameState, EntityState, CaptureEvent
from .api import _CONTEXT


class Game:
    """Simulates a match of Tag Battle."""

    def __init__(
        self,
        config: Optional[GameConfig] = None,
        chaser_commander: Optional[Callable] = None,
        runner_commander: Optional[Callable] = None,
    ):
        self.config = config or GameConfig()
        self.chaser_commander = chaser_commander
        self.runner_commander = runner_commander

        self.rng = random.Random(self.config.seed)
        self.state = GameState()
        self.history: List[Dict[str, Any]] = []

        # Reset engine context saved states
        _CONTEXT.saved_data_chaser = None
        _CONTEXT.saved_data_runner = None

        self._initialize_entities()

    def _initialize_entities(self) -> None:
        """Initialize chasers and runners positions."""
        self.state = GameState(turn=0)
        self.history = []

        # Chasers spawn
        for i in range(self.config.num_chasers):
            if self.config.initial_chasers and i < len(self.config.initial_chasers):
                x, y = self.config.initial_chasers[i]
            else:
                x = self.rng.uniform(0.0, self.config.field_width)
                y = self.rng.uniform(0.0, self.config.field_height)
            entity = EntityState(id=i, x=x, y=y, is_active=True)
            self.state.all_chasers[i] = entity
            self.state.chasers[i] = (x, y)

        # Runners spawn (ensuring no runner spawns within capture range of any chaser)
        min_safe_dist = max(self.config.capture_distance * 2.0, self.config.max_speed * 2.0)

        for i in range(self.config.num_runners):
            if self.config.initial_runners and i < len(self.config.initial_runners):
                x, y = self.config.initial_runners[i]
            else:
                # Retry until finding a position sufficiently far from all chasers
                best_x, best_y = 0.0, 0.0
                best_min_dist = -1.0

                for _ in range(1000):
                    cand_x = self.rng.uniform(0.0, self.config.field_width)
                    cand_y = self.rng.uniform(0.0, self.config.field_height)

                    # Compute minimum distance to all chasers
                    cand_min_dist = float("inf")
                    for cx, cy in self.state.chasers.values():
                        d = math.hypot(cand_x - cx, cand_y - cy)
                        if d < cand_min_dist:
                            cand_min_dist = d

                    if cand_min_dist >= min_safe_dist:
                        best_x, best_y = cand_x, cand_y
                        break
                    
                    if cand_min_dist > best_min_dist:
                        best_min_dist = cand_min_dist
                        best_x, best_y = cand_x, cand_y

                x, y = best_x, best_y

            entity = EntityState(id=i, x=x, y=y, is_active=True)
            self.state.all_runners[i] = entity
            self.state.runners[i] = (x, y)

        # Record initial frame (Turn 0)
        self._record_history_frame(new_captures=[])

    def _clip_movement(
        self,
        current_pos: Tuple[float, float],
        target_pos: Tuple[float, float],
        max_speed: float,
    ) -> Tuple[float, float]:
        """Compute new position clipped by max_speed and field boundaries."""
        cur_x, cur_y = current_pos
        tgt_x, tgt_y = target_pos

        dx = tgt_x - cur_x
        dy = tgt_y - cur_y
        dist = math.hypot(dx, dy)

        if dist <= max_speed:
            new_x = tgt_x
            new_y = tgt_y
        else:
            scale = max_speed / dist
            new_x = cur_x + dx * scale
            new_y = cur_y + dy * scale

        # Boundary clipping [0.0, field_width] x [0.0, field_height]
        new_x = max(0.0, min(self.config.field_width, new_x))
        new_y = max(0.0, min(self.config.field_height, new_y))
        return (new_x, new_y)

    def step(self) -> GameState:
        """Execute a single simulation step (1 turn)."""
        if self.state.is_finished:
            return self.state

        chaser_targets: Dict[int, Tuple[float, float]] = {}
        runner_targets: Dict[int, Tuple[float, float]] = {}

        # 1. Execute Chaser Commander
        if self.chaser_commander:
            _CONTEXT.reset_moves("chaser", self.config)
            try:
                self.chaser_commander(
                    self.state.chasers.copy(),
                    self.state.runners.copy(),
                    self.state.turn,
                )
                chaser_targets = _CONTEXT.get_moves()
            except Exception as e:
                print(f"[Warning] Error in Chaser Commander: {e}")

        # 2. Execute Runner Commander
        if self.runner_commander:
            _CONTEXT.reset_moves("runner", self.config)
            try:
                self.runner_commander(
                    self.state.chasers.copy(),
                    self.state.runners.copy(),
                    self.state.turn,
                )
                runner_targets = _CONTEXT.get_moves()
            except Exception as e:
                print(f"[Warning] Error in Runner Commander: {e}")

        # 3. Update positions for Chasers
        for cid, (cx, cy) in list(self.state.chasers.items()):
            target = chaser_targets.get(cid, (cx, cy))
            new_pos = self._clip_movement((cx, cy), target, self.config.max_speed)
            self.state.chasers[cid] = new_pos
            self.state.all_chasers[cid].x = new_pos[0]
            self.state.all_chasers[cid].y = new_pos[1]

        # 4. Update positions for active Runners
        for rid, (rx, ry) in list(self.state.runners.items()):
            target = runner_targets.get(rid, (rx, ry))
            new_pos = self._clip_movement((rx, ry), target, self.config.max_speed)
            self.state.runners[rid] = new_pos
            self.state.all_runners[rid].x = new_pos[0]
            self.state.all_runners[rid].y = new_pos[1]

        # 5. Capture checks
        current_turn = self.state.turn + 1
        new_captures: List[CaptureEvent] = []

        for rid, (rx, ry) in list(self.state.runners.items()):
            for cid, (cx, cy) in self.state.chasers.items():
                dist = math.hypot(rx - cx, ry - cy)
                if dist <= self.config.capture_distance:
                    event = CaptureEvent(
                        turn=current_turn,
                        chaser_id=cid,
                        runner_id=rid,
                        x=rx,
                        y=ry,
                    )
                    new_captures.append(event)
                    self.state.capture_events.append(event)

                    # Update runner status
                    self.state.all_runners[rid].is_active = False
                    self.state.all_runners[rid].captured_turn = current_turn
                    self.state.all_runners[rid].captured_by = cid
                    del self.state.runners[rid]
                    break  # Runner is captured

        self.state.turn = current_turn

        # 6. Check termination conditions
        if len(self.state.runners) == 0:
            self.state.is_finished = True
            self.state.score = current_turn
        elif current_turn >= self.config.max_turns:
            self.state.is_finished = True
            self.state.score = self.config.max_turns

        # 7. Record history frame
        self._record_history_frame(new_captures)

        return self.state

    def _record_history_frame(self, new_captures: List[CaptureEvent]) -> None:
        """Record frame for visualizer / replay."""
        frame = {
            "turn": self.state.turn,
            "chasers": {cid: list(pos) for cid, pos in self.state.chasers.items()},
            "runners": {rid: list(pos) for rid, pos in self.state.runners.items()},
            "captured_this_turn": [e.to_dict() for e in new_captures],
            "active_runners_count": len(self.state.runners),
            "is_finished": self.state.is_finished,
        }
        self.history.append(frame)

    def run(self) -> Dict[str, Any]:
        """Run the entire simulation until completion."""
        while not self.state.is_finished:
            self.step()

        return self.get_match_data()

    def get_match_data(self) -> Dict[str, Any]:
        """Export full match log and metadata as a JSON-serializable dictionary."""
        return {
            "config": self.config.to_dict(),
            "score": self.state.score,
            "final_turn": self.state.turn,
            "total_runners": self.config.num_runners,
            "captured_runners": self.config.num_runners - len(self.state.runners),
            "surviving_runners": len(self.state.runners),
            "capture_events": [e.to_dict() for e in self.state.capture_events],
            "frames": self.history,
        }

    # State Save & Load
    def save_state(self) -> Dict[str, Any]:
        """Serialize complete simulator state for lookahead/MCTS."""
        return {
            "config": self.config.to_dict(),
            "rng_state": self.rng.getstate(),
            "game_state": self.state.clone(),
            "saved_data_chaser": copy.deepcopy(_CONTEXT.saved_data_chaser),
            "saved_data_runner": copy.deepcopy(_CONTEXT.saved_data_runner),
        }

    def load_state(self, saved: Dict[str, Any]) -> None:
        """Restore complete simulator state."""
        self.config = GameConfig.from_dict(saved["config"])
        self.rng.setstate(saved["rng_state"])
        self.state = saved["game_state"].clone()
        _CONTEXT.saved_data_chaser = copy.deepcopy(saved.get("saved_data_chaser"))
        _CONTEXT.saved_data_runner = copy.deepcopy(saved.get("saved_data_runner"))
