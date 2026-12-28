"""Game state definitions for Tag Battle simulator."""

from dataclasses import dataclass, field, asdict
from typing import Dict, Tuple, List, Optional, Any
import copy


@dataclass
class EntityState:
    """State of a single entity (chaser or runner)."""
    id: int
    x: float
    y: float
    is_active: bool = True
    captured_turn: Optional[int] = None
    captured_by: Optional[int] = None

    @property
    def pos(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CaptureEvent:
    """Record of a runner being captured by a chaser."""
    turn: int
    chaser_id: int
    runner_id: int
    x: float
    y: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GameState:
    """Complete snapshot of the game at a specific turn."""
    turn: int = 0
    # Active entities as convenient mappings: {id: (x, y)}
    chasers: Dict[int, Tuple[float, float]] = field(default_factory=dict)
    runners: Dict[int, Tuple[float, float]] = field(default_factory=dict)  # Only alive runners

    # Detailed entities including history
    all_chasers: Dict[int, EntityState] = field(default_factory=dict)
    all_runners: Dict[int, EntityState] = field(default_factory=dict)

    # Events in this match
    capture_events: List[CaptureEvent] = field(default_factory=list)

    # Status
    is_finished: bool = False
    score: int = 0  # Number of turns survived / elapsed

    @property
    def active_runner_count(self) -> int:
        return len(self.runners)

    @property
    def chaser_count(self) -> int:
        return len(self.chasers)

    def clone(self) -> "GameState":
        """Create a deep copy of the game state."""
        return copy.deepcopy(self)

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to a JSON-serializable dictionary."""
        return {
            "turn": self.turn,
            "chasers": {str(k): list(v) for k, v in self.chasers.items()},
            "runners": {str(k): list(v) for k, v in self.runners.items()},
            "all_chasers": {str(k): v.to_dict() for k, v in self.all_chasers.items()},
            "all_runners": {str(k): v.to_dict() for k, v in self.all_runners.items()},
            "capture_events": [e.to_dict() for e in self.capture_events],
            "is_finished": self.is_finished,
            "score": self.score,
        }
