import chess

from aggregation.aggregator import Aggregator
from database.parquet_writer import ParquetWriter
from parser.pgn_parser import parse_headers, extract_moves
from chess_logic.incremental_hasher import IncrementalHasher
from chess_logic.move_encoder import encode_move
from chess_logic.rating import get_rating_bucket

from config import SHARD_DIR, WRITE_BATCH, FLUSH_GAMES


def worker(worker_id, game_queue):

    agg = Aggregator()

    shard_path = SHARD_DIR / f"shard_{worker_id}.parquet"
    writer = ParquetWriter(shard_path)

    enc = encode_move
    rat = get_rating_bucket

    games_since_flush = 0

    while True:

        item = game_queue.get()

        if item is None:
            break

        for game_text in item:

            headers = parse_headers(game_text)

            white_elo = headers.get("WhiteElo")

            if not white_elo:
                continue

            try:
                white_elo = int(white_elo)
            except ValueError:
                continue

            bucket = rat(white_elo)

            if bucket is None:
                continue

            result = headers.get("Result")

            board = chess.Board()
            hasher = IncrementalHasher(board)

            for san, tb in extract_moves(game_text):

                try:
                    move = board.parse_san(san)
                except (
                    chess.InvalidMoveError,
                    chess.IllegalMoveError,
                    chess.AmbiguousMoveError,
                    ValueError,
                ):
                    break

                pos_hash = hasher.before_push(board, move)

                board.push(move)

                agg.update(
                    pos_hash & 0x7FFFFFFFFFFFFFFF,
                    bucket,
                    enc(move),
                    result,
                    tb,
                )

            games_since_flush += 1

            # Flush if dictionary large
            if len(agg.data) >= WRITE_BATCH:
                rows = agg.flush()
                if rows:
                    writer.write_rows(rows)

            # Periodic flush safeguard
            if games_since_flush >= FLUSH_GAMES:
                rows = agg.flush()
                if rows:
                    writer.write_rows(rows)
                games_since_flush = 0

    # Final flush
    rows = agg.flush()

    if rows:
        writer.write_rows(rows)

    writer.close()
