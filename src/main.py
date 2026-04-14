import multiprocessing as mp
import chess
import re
import struct
from collections import defaultdict
from pathlib import Path

from parser.stream_reader import open_zst_stream
from parser.pgn_parser import read_games
from chess_logic.incremental_hasher import IncrementalHasher
from chess_logic.move_encoder import encode_move
from chess_logic.rating import get_rating_bucket
from chess_logic.time_utils import parse_clock, time_bucket
from aggregation.aggregator import Aggregator
from database.shard_writer import ShardWriter
from database.schema import initialize_database
from database.db_writer import DBWriter
from utils.logger import get_logger

from config import (
    DATASET_DIR,
    SHARD_DIR,
    WORKERS,
    QUEUE_SIZE,
    WRITE_BATCH,
    GAME_BATCH_SIZE,
)

logger = get_logger()

RESULT_SET = frozenset(("1-0", "0-1", "1/2-1/2", "*"))
HEADER_RE = re.compile(r'^\[(\w+)\s+"([^"]*)"\]')
MOVE_NUM_RE = re.compile(r"\d+\.+")
TOKEN_RE = re.compile(r"\{[^}]*\}|\S+")

ROW_STRUCT = struct.Struct("<QBB11I")


# -------------------------------------------------------
# PGN Parsing
# -------------------------------------------------------

def parse_headers(game_text: str):

    headers = {}

    for line in game_text.split("\n"):

        if not line.startswith("["):
            break

        m = HEADER_RE.match(line)

        if m:
            headers[m.group(1)] = m.group(2)

    return headers


def extract_moves(game_text: str):

    sep = game_text.find("\n\n")
    move_text = game_text[sep:] if sep != -1 else game_text

    tokens = TOKEN_RE.findall(move_text)

    results = []

    n = len(tokens)
    i = 0

    while i < n:

        tok = tokens[i]

        if tok.startswith("{"):
            i += 1
            continue

        if MOVE_NUM_RE.fullmatch(tok):
            i += 1
            continue

        if tok in RESULT_SET:
            break

        san = tok.rstrip("+#!?")

        if not san:
            i += 1
            continue

        tb = None

        if i + 1 < n and tokens[i + 1].startswith("{"):
            clock_secs = parse_clock(tokens[i + 1])
            tb = time_bucket(clock_secs)
            i += 2
        else:
            i += 1

        results.append((san, tb))

    return results


# -------------------------------------------------------
# Worker
# -------------------------------------------------------

def worker(worker_id, game_queue):

    agg = Aggregator()

    shard_path = SHARD_DIR / f"shard_{worker_id}.bin"

    shard = ShardWriter(shard_path)

    enc = encode_move
    rat = get_rating_bucket

    while True:

        item = game_queue.get()

        if item is None:
            break

        for game_text in item:

            headers = parse_headers(game_text)

            white_elo = headers.get("WhiteElo")

            if not white_elo:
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
                except Exception:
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

        if len(agg.data) >= WRITE_BATCH:

            rows = agg.flush()

            if rows:
                shard.write_rows(rows)

    rows = agg.flush()

    if rows:
        shard.write_rows(rows)

    shard.close()


# -------------------------------------------------------
# Merge Shards → SQLite
# -------------------------------------------------------

def merge_shards(shard_dir):

    print("Merging shards into database...")

    initialize_database()

    db = DBWriter()

    agg = defaultdict(lambda: [0] * 11)

    shard_files = sorted(Path(shard_dir).glob("shard_*.bin"))

    print(f"Found {len(shard_files)} shard files")

    total_rows = 0

    for shard in shard_files:

        print(f"Reading {shard}")

        with open(shard, "rb") as f:

            while True:

                data = f.read(ROW_STRUCT.size)

                if not data:
                    break

                pos, bucket, move, *stats = ROW_STRUCT.unpack(data)

                key = (pos, bucket, move)

                cur = agg[key]

                for i in range(11):
                    cur[i] += stats[i]

                total_rows += 1

    print(f"Read {total_rows:,} shard rows")

    rows = []

    for (pos, bucket, move), stats in agg.items():

        rows.append((pos, bucket, move, *stats))

    print(f"Writing {len(rows):,} rows to database")

    db.write_batch(rows)

    db.close()

    print("Merge complete")

    # remove shards after merge
    for shard in shard_files:
        shard.unlink()

    print("Shard files removed")


# -------------------------------------------------------
# Main Processing
# -------------------------------------------------------

def process_file(file_path):

    game_queue = mp.Queue(maxsize=QUEUE_SIZE)

    workers = []

    for i in range(WORKERS):

        p = mp.Process(
            target=worker,
            args=(i, game_queue),
        )

        p.start()

        workers.append(p)

    stream = open_zst_stream(file_path)

    games_read = 0
    buffer = []

    MAX_GAMES = 200_000

    logger.info(
        f"Starting with {WORKERS} workers. "
        f"Queue holds up to {QUEUE_SIZE * GAME_BATCH_SIZE:,} games."
    )

    for game_text in read_games(stream):

        if games_read >= MAX_GAMES:
            break

        buffer.append(game_text)

        games_read += 1

        if len(buffer) >= GAME_BATCH_SIZE:

            game_queue.put(buffer)

            buffer = []

        if games_read % 10000 == 0:

            try:
                buffered = game_queue.qsize() * GAME_BATCH_SIZE
            except NotImplementedError:
                buffered = 0

            logger.info(f"Read {games_read:,} games (~{buffered:,} buffered)")

    if buffer:
        game_queue.put(buffer)

    logger.info("Stopping workers...")

    for _ in workers:
        game_queue.put(None)

    for p in workers:
        p.join()

    logger.info(f"Finished ingestion. Total games read: {games_read:,}")

    merge_shards(SHARD_DIR)


# -------------------------------------------------------

if __name__ == "__main__":

    dataset = DATASET_DIR / "lichess_db_standard_rated_2017-01.pgn.zst"

    process_file(dataset)
