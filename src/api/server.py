from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path

import chess

from gameplay.game_controller import GameController
from chess_logic.hashing import get_position_hash


app = FastAPI()

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

game = None


# Human-readable labels matching DB columns:
# t_0_1, t_1_3, t_3_10, t_10_30, t_30_60, t_60_180, t_180_plus
TIME_BUCKET_LABELS = [
    "<1s", "1-3s", "3-10s", "10-30s", "30-60s", "1-3 min", "3-5 min"
]


def get_dominant_time_label(time_buckets):
    """Returns the label of the most common time bucket for a move."""
    if not time_buckets or max(time_buckets) == 0:
        return "unknown"
    idx = list(time_buckets).index(max(time_buckets))
    return TIME_BUCKET_LABELS[idx]


class StartRequest(BaseModel):
    rating: int


class MoveRequest(BaseModel):
    move: str


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.post("/start")
def start_game(req: StartRequest):

    global game

    game = GameController(req.rating)

    return {
        "status": "ok",
        "board": game.board.fen()
    }


@app.post("/move")
def player_move(req: MoveRequest):

    global game

    if game is None:
        return {"status": "error", "message": "Game not started"}

    ok, err = game.player_move(req.move)

    if not ok:
        return {"status": "error", "message": err}

    if game.board.is_game_over():

        return {
            "status": "game_over",
            "board": game.board.fen(),
            "result": game.board.result()
        }

    bot_move = game.bot_move()

    if bot_move is None:

        return {
            "status": "game_over",
            "board": game.board.fen(),
            "result": game.board.result()
        }

    return {
        "status": "ok",
        "board": game.board.fen(),
        "bot_move": bot_move.uci(),
        "bot_info": game.bot.last_decision
    }


@app.get("/stats")
def get_position_stats():

    if game is None:
        return []

    board = game.board.copy()

    pos_hash = get_position_hash(board)

    moves = sorted(
        game.bot.lookup.get_moves(
            pos_hash,
            game.bot.rating_bucket
        ),
        key=lambda m: m["count"],
        reverse=True
    )

    result = []

    for m in moves[:10]:

        move_id = m["move_id"]

        from_sq = move_id >> 10
        to_sq = (move_id >> 4) & 63
        promo = move_id & 15

        promotion = promo if promo != 0 else None

        move = chess.Move(from_sq, to_sq, promotion=promotion)

        if move in board.legal_moves:
            san = board.san(move)
        else:
            san = "?"

        # Null-safe winrate
        wins = m["wins"] or 0
        draws = m["draws"] or 0
        count = m["count"] or 0

        winrate = (wins + 0.5 * draws) / max(count, 1)

        result.append({
            "move": san,
            "count": count,
            "winrate": round(winrate * 100, 1),
            "typical_time": get_dominant_time_label(list(m["time_buckets"])),
        })

    return result

