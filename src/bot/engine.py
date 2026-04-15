import chess
import random
import time

from bot.position_lookup import PositionLookup
from bot.move_sampler import MoveSampler
from bot.fallback_engine import FallbackEngine
from chess_logic.rating import get_rating_bucket
from chess_logic.hashing import get_position_hash


# Real-game time bucket ranges (seconds)
TIME_BUCKETS = [
    (0, 1),
    (1, 3),
    (3, 10),
    (10, 30),
    (30, 60),
    (60, 180),
    (180, 300),
]

# Human-readable labels matching DB columns:
# t_0_1, t_1_3, t_3_10, t_10_30, t_30_60, t_60_180, t_180_plus
TIME_BUCKET_LABELS = [
    "<1s", "1-3s", "3-10s", "10-30s", "30-60s", "1-3 min", "3-5 min"
]

# Cap the bot's actual sleep so it never waits more than 5 seconds
MAX_DELAY_SECONDS = 5


def sample_move_time(time_buckets):

    total = sum(time_buckets)

    if total == 0:
        return random.uniform(0.5, 2)

    probs = [x / total for x in time_buckets]

    bucket = random.choices(range(len(TIME_BUCKETS)), weights=probs)[0]

    low, high = TIME_BUCKETS[bucket]

    return random.uniform(low, high)


def get_dominant_time_label(time_buckets):
    """Returns the label of the most common time bucket for a move."""
    if not time_buckets or max(time_buckets) == 0:
        return "unknown"
    idx = list(time_buckets).index(max(time_buckets))
    return TIME_BUCKET_LABELS[idx]


def safe_winrate(wins, draws, count):
    """Null-safe winrate — guards against NULL values from the DB."""
    wins = wins or 0
    draws = draws or 0
    count = count or 0
    return (wins + 0.5 * draws) / max(count, 1)


class BotEngine:

    def __init__(self, rating):

        self.rating = rating
        self.rating_bucket = get_rating_bucket(rating)

        self.lookup = PositionLookup()
        self.sampler = MoveSampler(rating)
        self.fallback = FallbackEngine()

        self.cache = {}

        self.last_decision = None

    def _decode_moves(self, board, moves):
        """
        Decodes raw DB rows into dicts with move objects, SAN, stats,
        and typical time label. Illegal moves are filtered out.
        """
        legal_moves = set(board.legal_moves)
        decoded = []

        for m in moves:

            move_id = m["move_id"]
            from_sq = move_id >> 10
            to_sq = (move_id >> 4) & 63
            promo = move_id & 15
            promotion = promo if promo != 0 else None

            move = chess.Move(from_sq, to_sq, promotion=promotion)

            if move not in legal_moves:
                continue

            count = m["count"] or 0
            wins = m["wins"] or 0
            draws = m["draws"] or 0
            time_buckets = list(m["time_buckets"])

            decoded.append({
                "move_obj": move,
                "san": board.san(move),
                "count": count,
                "winrate": round(safe_winrate(wins, draws, count) * 100, 1),
                "typical_time": get_dominant_time_label(time_buckets),
                "time_buckets": time_buckets,
                "raw": m,
            })

        return decoded

    def choose_move(self, board: chess.Board):

        if board.is_game_over():
            return None

        pos_hash = get_position_hash(board)

        if pos_hash in self.cache:
            moves = self.cache[pos_hash]
        else:
            moves = self.lookup.get_moves(pos_hash, self.rating_bucket)
            self.cache[pos_hash] = moves

        legal_moves = list(board.legal_moves)

        if not legal_moves:
            return None

        # Fallback: position not in DB at all
        if not moves:

            move = self.fallback.choose_move(board)
            delay = min(random.uniform(0.5, 2), MAX_DELAY_SECONDS)

            self.last_decision = {
                "move": board.san(move),
                "games": 0,
                "winrate": 0,
                "typical_time": "unknown",
                "delay": round(delay, 2),
                "candidates": [],
            }

            time.sleep(delay)
            return move

        decoded = self._decode_moves(board, moves)

        # All DB moves turned out to be illegal — use fallback
        if not decoded:

            move = self.fallback.choose_move(board)
            delay = min(random.uniform(0.5, 2), MAX_DELAY_SECONDS)

            self.last_decision = {
                "move": board.san(move),
                "games": 0,
                "winrate": 0,
                "typical_time": "unknown",
                "delay": round(delay, 2),
                "candidates": [],
            }

            time.sleep(delay)
            return move

        # Use MoveSampler (win-rate + popularity weighted) to pick the move
        chosen_raw = self.sampler.sample([d["raw"] for d in decoded])
        chosen = next((d for d in decoded if d["raw"] is chosen_raw), decoded[0])

        # Sample delay from the chosen move's real-game time distribution
        # then cap it so the bot never actually waits minutes
        delay = min(sample_move_time(chosen["time_buckets"]), MAX_DELAY_SECONDS)

        # Remaining moves sorted by popularity = what the bot could have played
        candidates = sorted(
            [d for d in decoded if d["san"] != chosen["san"]],
            key=lambda d: d["count"],
            reverse=True,
        )

        self.last_decision = {
            "move": chosen["san"],
            "games": chosen["count"],
            "winrate": chosen["winrate"],
            "typical_time": chosen["typical_time"],
            "delay": round(delay, 2),
            "candidates": [
                {
                    "move": c["san"],
                    "count": c["count"],
                    "winrate": c["winrate"],
                    "typical_time": c["typical_time"],
                }
                for c in candidates[:4]
            ],
        }

        time.sleep(delay)
        return chosen["move_obj"]

