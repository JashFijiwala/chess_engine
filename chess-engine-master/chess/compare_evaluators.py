"""Compare learned vs handcrafted evaluation by headless self-play."""
from __future__ import annotations

import argparse
import random
from typing import Dict, Tuple

import ChessEngine
import ChessAI


def evaluate_position(game_state: ChessEngine.GameState, use_learned: bool) -> float:
    prev = getattr(ChessAI, "USE_LEARNED_EVAL", False)
    ChessAI.set_learned_mode(use_learned)
    try:
        return ChessAI.scoreBoard(game_state)
    finally:
        ChessAI.set_learned_mode(prev)


def select_move(game_state: ChessEngine.GameState, moves, use_learned: bool) -> Tuple[float, object]:
    best_score = None
    best_moves = []
    for move in moves:
        mover_is_white = game_state.white_to_move
        game_state.makeMove(move)
        score = evaluate_position(game_state, use_learned)
        game_state.undoMove()
        if not mover_is_white:
            score = -score
        if best_score is None or score > best_score:
            best_score = score
            best_moves = [move]
        elif score == best_score:
            best_moves.append(move)
    return best_score if best_score is not None else 0.0, random.choice(best_moves) if best_moves else None


def play_game(max_moves: int, white_learned: bool, epsilon: float) -> int:
    gs = ChessEngine.GameState()
    move_count = 0
    while move_count < max_moves:
        moves = gs.getValidMoves()
        if not moves:
            break
        use_learned = white_learned if gs.white_to_move else (not white_learned)
        if random.random() < epsilon:
            move = random.choice(moves)
        else:
            _, move = select_move(gs, moves, use_learned)
            if move is None:
                move = random.choice(moves)
        gs.makeMove(move)
        move_count += 1
        if gs.checkmate:
            return -1 if gs.white_to_move else +1
        if gs.stalemate:
            return 0
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=10)
    parser.add_argument("--max-moves", type=int, default=160)
    parser.add_argument("--epsilon", type=float, default=0.0, help="Random move rate for tie-breaking")
    args = parser.parse_args()

    ChessAI.set_learned_mode(True)

    results: Dict[str, Dict[int, int]] = {"learned": {+1: 0, 0: 0, -1: 0}, "handcrafted": {+1: 0, 0: 0, -1: 0}}

    for game_index in range(args.games):
        white_learned = (game_index % 2 == 0)
        res = play_game(args.max_moves, white_learned, args.epsilon)
        if white_learned:
            if res == +1:
                results["learned"][+1] += 1
                results["handcrafted"][-1] += 1
            elif res == -1:
                results["learned"][-1] += 1
                results["handcrafted"][+1] += 1
            else:
                results["learned"][0] += 1
                results["handcrafted"][0] += 1
        else:
            if res == +1:
                results["learned"][-1] += 1
                results["handcrafted"][+1] += 1
            elif res == -1:
                results["learned"][+1] += 1
                results["handcrafted"][-1] += 1
            else:
                results["learned"][0] += 1
                results["handcrafted"][0] += 1
        print(f"Game {game_index + 1}/{args.games} result={res:+d} (learned as {'white' if white_learned else 'black'})")

    print("Summary:")
    for name, table in results.items():
        print(f"  {name}: wins={table.get(+1,0)}, draws={table.get(0,0)}, losses={table.get(-1,0)}")


if __name__ == "__main__":
    main()
