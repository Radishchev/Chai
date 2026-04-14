from pathlib import Path
import multiprocessing as mp

BASE_DIR     = Path(__file__).resolve().parent.parent
DATA_DIR     = BASE_DIR / "data"
DATASET_DIR  = DATA_DIR / "datasets"
DATABASE_DIR = DATA_DIR / "databases"
LOG_DIR      = BASE_DIR / "logs"
SHARD_DIR = DATA_DIR / "shards"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

DB_FILE = DATABASE_DIR / "chess_stats.db"

WORKERS = 10

GAME_BATCH_SIZE = 600

QUEUE_SIZE = 32

WRITE_BATCH = 60000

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
