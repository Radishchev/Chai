import multiprocessing as mp
import chess
import re
from parser.stream_reader import open_zst_stream
from parser.pgn_parser import read_games
from chess_logic.incremental_hasher import IncrementalHasher
from chess_logic.move_encoder import encode_move
from chess_logic.rating import get_rating_bucket
from chess_logic.time_utils import parse_clock, time_bucket
from aggregation.aggregator import Aggregator
from database.schema import initialize_database
from database.db_writer import DBWriter
from utils.logger import get_logger
from config import DATASET_DIR, WORKERS, QUEUE_SIZE, WRITE_BATCH, GAME_BATCH_SIZE

logger = get_logger()

RESULT_SET  = frozenset(("1-0", "0-1", "1/2-1/2", "*"))
HEADER_RE   = re.compile(r'^\[(\w+)\s+"([^"]*)"\]')
MOVE_NUM_RE = re.compile(r"\d+\.+")
SAN_CLEAN   = re.compile(r"[+#?!]+")

TOKEN_RE = re.compile(r"\{[^}]*\}|\S+")


def parse_headers(game_text: str) -> dict:
    headers = {}
    for line in game_text.split("\n"):
        if not line.startswith("["):
            break
        m = HEADER_RE.match(line)
        if m:
            headers[m.group(1)] = m.group(2)
    return headers


def extract_moves(game_text: str) -> list[tuple[str, int | None]]:
    
    sep = game_text.find("\n\n")
    move_text = game_text[sep:] if sep != -1 else game_text

    tokens  = TOKEN_RE.findall(move_text)
    results = []
    n       = len(tokens)
    i       = 0
    _sub    = SAN_CLEAN.sub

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

        san = _sub("", tok)
        if not san:
            i += 1
            continue

        tb = None
        if i + 1 < n and tokens[i + 1].startswith("{"):
            clock_secs = parse_clock(tokens[i + 1])
            tb = time_bucket(clock_secs)   # None if game has no clock annotations
            i += 2
        else:
            i += 1

        results.append((san, tb))

    return results


def worker(game_queue: mp.Queue, result_queue: mp.Queue) -> None:

    agg = Aggregator()
    enc = encode_move
    rat = get_rating_bucket

    while True:
        item = game_queue.get()
        if item is None:
            break

        for game_text in item:
            headers   = parse_headers(game_text)
            white_elo = headers.get("WhiteElo")
            if not white_elo:
                continue

            bucket = rat(white_elo)
            if bucket is None:
                continue

            result = headers.get("Result")
            board  = chess.Board()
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
                agg.update(pos_hash & 0x7FFFFFFFFFFFFFFF, bucket, enc(move), result, tb)

        if len(agg.data) > WRITE_BATCH:
            result_queue.put(agg.flush())

    result_queue.put(agg.flush())
    result_queue.put(None)


def writer(result_queue: mp.Queue, n_workers: int, error_event: mp.Event) -> None:
    
    try:
        db      = DBWriter()
        done    = 0
        while done < n_workers:
            rows = result_queue.get()
            if rows is None:
                done += 1
                continue
            if rows:
                db.write_batch(rows)
        db.close()
    except Exception as exc:
        logger.error(f"Writer process crashed: {exc}", exc_info=True)
        error_event.set()


def process_file(file_path) -> None:
    initialize_database()

    game_queue   = mp.Queue(maxsize=QUEUE_SIZE)
    result_queue = mp.Queue()
    writer_error = mp.Event()

    worker_procs = [
        mp.Process(target=worker, args=(game_queue, result_queue))
        for _ in range(WORKERS)
    ]
    for p in worker_procs:
        p.start()

    writer_proc = mp.Process(target=writer, args=(result_queue, WORKERS, writer_error))
    writer_proc.start()

    stream     = open_zst_stream(file_path)
    games_read = 0
    buffer     = []

    logger.info(
        f"Starting with {WORKERS} workers.  "
        f"Queue holds up to {QUEUE_SIZE * GAME_BATCH_SIZE:,} games before blocking."
    )

    for game_text in read_games(stream):
        if writer_error.is_set():
            logger.error("Writer crashed — aborting.")
            for p in worker_procs:
                p.terminate()
            writer_proc.terminate()
            return

        buffer.append(game_text)
        games_read += 1

        if len(buffer) >= GAME_BATCH_SIZE:
            game_queue.put(buffer)
            buffer = []

        if games_read % 10_000 == 0:
            logger.info(
                f"Read {games_read:,} games  "
                f"(~{game_queue.qsize() * GAME_BATCH_SIZE:,} buffered)"
            )

    if buffer:
        game_queue.put(buffer)

    for _ in worker_procs:
        game_queue.put(None)

    for p in worker_procs:
        p.join()

    writer_proc.join()

    if writer_error.is_set():
        logger.error("Writer crashed during processing — database may be incomplete.")
    else:
        logger.info(f"Done. Total games read: {games_read:,}")


if __name__ == "__main__":
    dataset = DATASET_DIR / "lichess_sample.pgn.zst"
    process_file(dataset)
