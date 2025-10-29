"""
Headless self-play trainer for a lightweight learned evaluation.

Approach:
- 1-ply epsilon-greedy move selection guided by the current LearnedEvaluator.
- After each game, do SGD on a linear model to fit terminal outcome (white=+1, draw=0, black=-1).
- Saves weights to learned_weights.json.

Usage (quick run):
  python -m chess.train_headless --games 2 --max-moves 120 --epsilon 0.25 --alpha 0.001
"""
from __future__ import annotations

import argparse
import random
import time
from typing import List, Tuple, Dict

# Support running as a script or as a module
try:
    from . import ChessEngine, ChessAI, LearnedEvaluator  # type: ignore
except Exception:
    import os, sys
    sys.path.append(os.path.dirname(__file__))
    import ChessEngine  # type: ignore
    import ChessAI  # type: ignore
    import LearnedEvaluator  # type: ignore


def evaluate_one_ply(game_state, moves) -> Tuple[float, object]:
    """Return (score, move) selecting best for side to move using 1-ply evaluation."""
    best_score = -1e9 if game_state.white_to_move else 1e9
    best_move = None
    for mv in moves:
        game_state.makeMove(mv)
        # Evaluation is white-positive. If it's black to move initially, maximizing means minimizing eval.
        score = LearnedEvaluator.evaluate(game_state)
        game_state.undoMove()
        if game_state.white_to_move:
            if score > best_score:
                best_score, best_move = score, mv
        else:
            if score < best_score:
                best_score, best_move = score, mv
    return best_score, best_move


def play_game(max_moves: int, epsilon: float) -> Tuple[int, List[Dict[str, float]]]:
    """Play a single game, return (result, feature_list).
    result: +1 white win, 0 draw/stalemate, -1 black win.
    feature_list: list of feature dicts (white-positive) along the game trajectory.
    """
    gs = ChessEngine.GameState()
    feats: List[Dict[str, float]] = []

    # Make sure AI uses learned evaluation during this headless run
    ChessAI.set_learned_mode(True)

    move_counter = 0
    while move_counter < max_moves:
        moves = gs.getValidMoves()
        if not moves:
            break

        # collect features before the move (state value target is terminal outcome)
        feats.append(LearnedEvaluator.features(gs))

        # epsilon-greedy selection
        if random.random() < epsilon:
            move = random.choice(moves)
        else:
            _, move = evaluate_one_ply(gs, moves)
            if move is None:
                move = random.choice(moves)

        gs.makeMove(move)
        move_counter += 1

        # terminal checks
        if gs.checkmate:
            if gs.white_to_move:
                return -1, feats  # black delivered mate
            else:
                return +1, feats  # white delivered mate
        if gs.stalemate:
            return 0, feats

    # Max moves reached -> treat as draw
    return 0, feats


def sgd_update(weights: Dict[str, float], samples: List[Dict[str, float]], target: float, alpha: float) -> None:
    """Stochastic gradient step for linear regression to target value.
    loss = (w·x - target)^2 / 2; grad = (w·x - target) * x
    """
    # Average gradient across all samples (simple Monte Carlo)
    if not samples:
        return
    # compute mean feature vector
    mean_feat: Dict[str, float] = {}
    for x in samples:
        for k, v in x.items():
            mean_feat[k] = mean_feat.get(k, 0.0) + float(v)
    for k in mean_feat.keys():
        mean_feat[k] /= len(samples)

    pred = sum(weights.get(k, 0.0) * mean_feat.get(k, 0.0) for k in mean_feat.keys())
    err = pred - float(target)
    for k in mean_feat.keys():
        weights[k] = weights.get(k, 0.0) - alpha * err * mean_feat[k]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=5, help="Number of self-play games")
    parser.add_argument("--max-moves", type=int, default=160, help="Move cap per game")
    parser.add_argument("--epsilon", type=float, default=0.25, help="Random move chance")
    parser.add_argument("--alpha", type=float, default=0.002, help="SGD learning rate")
    args = parser.parse_args()

    random.seed(42)
    weights = LearnedEvaluator.get_weights().copy()

    t0 = time.time()
    results = {+1: 0, 0: 0, -1: 0}
    for g in range(1, args.games + 1):
        result, feat_seq = play_game(args.max_moves, args.epsilon)
        results[result] += 1
        sgd_update(weights, feat_seq, result, args.alpha)
        print(f"Game {g}/{args.games}: result={result:+d}, positions={len(feat_seq)}")

    LearnedEvaluator.save_weights(weights)
    dt = time.time() - t0
    print("Training done in %.2fs" % dt)
    print("Results:", results)


if __name__ == "__main__":
    main()
