import multiprocessing as mp

from parser.stream_reader import open_zst_stream
from parser.pgn_parser import read_games
from pipeline.worker import worker
from database.build_database import build_database
from utils.logger import get_logger

from config import (
    WORKERS,
    QUEUE_SIZE,
    GAME_BATCH_SIZE,
    MAX_GAMES,
)

logger = get_logger()


def process_dataset(file_path):

    mp.set_start_method("spawn", force=True)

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

    logger.info(
        f"Starting with {WORKERS} workers. "
        f"Queue holds up to {QUEUE_SIZE * GAME_BATCH_SIZE:,} games."
    )

    for game_text in read_games(stream):

        if MAX_GAMES is not None and games_read >= MAX_GAMES:
            logger.info(f"Reached MAX_GAMES limit ({MAX_GAMES:,})")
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

            logger.info(
                f"Read {games_read:,} games (~{buffered:,} buffered)"
            )

    if buffer:
        game_queue.put(buffer)

    logger.info("Stopping workers...")

    for _ in workers:
        game_queue.put(None)

    for p in workers:
        p.join()

    logger.info(f"Finished ingestion. Total games read: {games_read:,}")

    logger.info("Building DuckDB database from parquet shards")

    build_database()

    logger.info("Pipeline complete")
