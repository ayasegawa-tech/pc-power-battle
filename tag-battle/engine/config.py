"""Game configuration for Tag Battle simulator."""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Tuple, Dict, Any


@dataclass
class GameConfig:
    """Configuration parameters for a Tag Battle match."""

    # Field dimensions: [0.0, field_width] x [0.0, field_height]
    field_width: float = 1.0
    field_height: float = 1.0

    # Entity counts
    num_chasers: int = 5
    num_runners: int = 10

    # Physics and game rules
    max_speed: float = 0.02
    capture_distance: float = 0.02
    max_turns: int = 10000

    # Random seed (None for non-deterministic / random)
    seed: Optional[int] = None

    # Custom initial spawn positions: [(x, y), ...]
    # If None, entities will spawn randomly within [0, 1] x [0, 1]
    initial_chasers: Optional[List[Tuple[float, float]]] = None
    initial_runners: Optional[List[Tuple[float, float]]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameConfig":
        """Create GameConfig from dictionary."""
        # Convert list of lists to list of tuples if needed
        initial_chasers = data.get("initial_chasers")
        if initial_chasers is not None:
            initial_chasers = [tuple(p) for p in initial_chasers]
        
        initial_runners = data.get("initial_runners")
        if initial_runners is not None:
            initial_runners = [tuple(p) for p in initial_runners]

        return cls(
            field_width=data.get("field_width", 1.0),
            field_height=data.get("field_height", 1.0),
            num_chasers=data.get("num_chasers", 5),
            num_runners=data.get("num_runners", 10),
            max_speed=data.get("max_speed", 0.02),
            capture_distance=data.get("capture_distance", 0.02),
            max_turns=data.get("max_turns", 1000),
            seed=data.get("seed"),
            initial_chasers=initial_chasers,
            initial_runners=initial_runners,
        )
