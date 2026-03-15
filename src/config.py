from pathlib import Path
import multiprocessing as mp

BASE_DIR     = Path(__file__).resolve().parent.parent
DATA_DIR     = BASE_DIR / "data"
DATASET_DIR  = DATA_DIR / "datasets"
DATABASE_DIR = DATA_DIR / "databases"
LOG_DIR      = BASE_DIR / "logs"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

DB_FILE = DATABASE_DIR / "chess_stats.db"

WORKERS = max(1, mp.cpu_count() - 1)

GAME_BATCH_SIZE = 500

QUEUE_SIZE = 40

WRITE_BATCH = 500_000

RATING_BUCKET_SIZE = 100

TIME_BUCKETS = [
    (0,   1),
    (1,   3),
    (3,   10),
    (10,  30),
    (30,  60),
    (60,  180),
    (180, None),
]