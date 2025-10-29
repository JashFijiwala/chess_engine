"""
Learned (or tunable) evaluation plug-in for ChessAI.
Pure Python, minimal deps. Stores weights in JSON alongside this file.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Tuple

# Path to weights file (local to this module)
_WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "learned_weights.json")


def _safe_load_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _safe_save_json(path: str, data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# Default weights for linear evaluation (white-positive)
# You can train these via train_headless.py
DEFAULT_WEIGHTS: Dict[str, float] = {
    "material_diff": 1.0,
    "psqt_diff": 0.2,
    "mobility_diff": 0.05,
    "bishop_pair_diff": 0.3,
    "pawn_advancement_diff": 0.01,
}

_weights: Dict[str, float] | None = None


def get_weights() -> Dict[str, float]:
    global _weights
    if _weights is None:
        data = _safe_load_json(_WEIGHTS_PATH)
        if isinstance(data, dict) and all(isinstance(v, (int, float)) for v in data.values()):
            _weights = {**DEFAULT_WEIGHTS, **data}
        else:
            _weights = DEFAULT_WEIGHTS.copy()
    return _weights


def save_weights(new_weights: Dict[str, float]) -> None:
    """Persist weights to disk and set active."""
    global _weights
    _weights = new_weights.copy()
    _safe_save_json(_WEIGHTS_PATH, _weights)


def _material_and_psqt(game_state) -> Tuple[float, float]:
    """Return (material_white - material_black, psqt_white - psqt_black)."""
    try:
        from .ChessAI import piece_score, piece_position_scores  # type: ignore
    except Exception:
        import ChessAI as _CA  # type: ignore
        piece_score = _CA.piece_score
        piece_position_scores = _CA.piece_position_scores

    material_w = material_b = 0.0
    psqt_w = psqt_b = 0.0
    board = game_state.board
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if piece == "--":
                continue
            side = piece[0]
            kind = piece[1]
            base = float(piece_score.get(kind, 0))
            ps = 0.0
            if kind != "K":
                try:
                    ps = float(piece_position_scores[piece][r][c])
                except Exception:
                    ps = 0.0
            if side == "w":
                material_w += base
                psqt_w += ps
            else:
                material_b += base
                psqt_b += ps
    return (material_w - material_b), (psqt_w - psqt_b)


def _mobility_diff(game_state) -> float:
    """Difference in number of legal moves (white - black) from position."""
    # We must not mutate state permanently; use getValidMoves with side-to-move trick
    # Snapshot whose turn it is
    current = game_state.white_to_move
    moves_now = len(game_state.getValidMoves())
    # Toggle side, count moves, and toggle back
    game_state.white_to_move = not current
    opp_moves = len(game_state.getValidMoves())
    game_state.white_to_move = current
    return float(moves_now - opp_moves) if current else float(opp_moves - moves_now)


def _bishop_pair_diff(game_state) -> float:
    b_w = _has_bishop_pair(game_state, "w")
    b_b = _has_bishop_pair(game_state, "b")
    return float(b_w - b_b)


def _has_bishop_pair(game_state, side: str) -> int:
    count = 0
    for r in range(8):
        for c in range(8):
            piece = game_state.board[r][c]
            if piece == "--":
                continue
            if piece[0] == side and piece[1] == "B":
                count += 1
    return 1 if count >= 2 else 0


def _pawn_advancement_diff(game_state) -> float:
    """White pawn rank sum - black pawn rank sum (encourage space)."""
    w_sum = b_sum = 0
    for r in range(8):
        for c in range(8):
            piece = game_state.board[r][c]
            if piece == "--":
                continue
            if piece == "wp":
                # From white perspective, rank 7 is home rank index=6; advancement means lower r index
                w_sum += (7 - r)
            elif piece == "bp":
                b_sum += r
    return float(w_sum - b_sum)


def features(game_state) -> Dict[str, float]:
    mat_diff, psqt_diff = _material_and_psqt(game_state)
    feats = {
        "material_diff": mat_diff,
        "psqt_diff": psqt_diff,
        "mobility_diff": _mobility_diff(game_state),
        "bishop_pair_diff": _bishop_pair_diff(game_state),
        "pawn_advancement_diff": _pawn_advancement_diff(game_state),
    }
    return feats


def evaluate(game_state) -> float:
    """Return evaluation (white-positive). Does not include terminal bonuses."""
    w = get_weights()
    x = features(game_state)
    return sum(w.get(k, 0.0) * x.get(k, 0.0) for k in x.keys())
