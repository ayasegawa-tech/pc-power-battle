"""
Public API functions for Commander bot programs.
Bots import `move`, `save_data`, `load_data`, `get_config` from this module or `engine`.
"""

import copy
from typing import Dict, Tuple, Any, Optional


class BotContext:
    """Thread-local / simulation context holding commands and state for current bot."""
    def __init__(self):
        self.current_role: Optional[str] = None  # "chaser" or "runner"
        self.config: Optional[Any] = None
        self.moves: Dict[int, Tuple[float, float]] = {}
        self.saved_data_chaser: Any = None
        self.saved_data_runner: Any = None

    def reset_moves(self, role: str, config: Any) -> None:
        self.current_role = role
        self.config = config
        self.moves = {}

    def get_moves(self) -> Dict[int, Tuple[float, float]]:
        return self.moves.copy()


# Global execution context managed by the simulation engine
_CONTEXT = BotContext()


def move(entity_id: int, x: float, y: float) -> None:
    """
    操作個体の次フレームの目標座標 (x, y) を指定します。

    Args:
        entity_id: 個体 ID (int)
        x: 目標の X 座標 (float)
        y: 目標の Y 座標 (float)
    """
    _CONTEXT.moves[int(entity_id)] = (float(x), float(y))


def save_data(data: Any) -> None:
    """
    任意の内部状態データ（リスト、辞書、オブジェクト、数値など何でも）を保存します。
    次のターンに `load_data()` で取得できます。

    Args:
        data: 保存したい任意のデータ
    """
    copied = copy.deepcopy(data)
    if _CONTEXT.current_role == "chaser":
        _CONTEXT.saved_data_chaser = copied
    elif _CONTEXT.current_role == "runner":
        _CONTEXT.saved_data_runner = copied


def load_data() -> Any:
    """
    前フレームで `save_data()` に保存した内部状態データを取得します。
    初回や未保存の場合は None が返ります。

    Returns:
        保存されたデータ（初回は None）
    """
    if _CONTEXT.current_role == "chaser":
        return copy.deepcopy(_CONTEXT.saved_data_chaser)
    elif _CONTEXT.current_role == "runner":
        return copy.deepcopy(_CONTEXT.saved_data_runner)
    return None


def get_config() -> Any:
    """
    現在のゲーム設定オブジェクト（GameConfig）を取得します。
    
    プロパティ例:
    - config.max_speed: 1ターンの最大移動距離 (0.02)
    - config.capture_distance: 捕獲判定の距離 (0.02)
    - config.field_width: フィールドの幅 (1.0)
    - config.field_height: フィールドの高さ (1.0)
    - config.max_turns: 最大ターン数 (10000)
    - config.num_chasers: 鬼の数 (5)
    - config.num_runners: 逃走者の数 (10)
    """
    return _CONTEXT.config
