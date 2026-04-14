import struct
import duckdb
import pyarrow as pa
from pathlib import Path

from config import SHARD_DIR, DATABASE_DIR
from database.schema import initialize_database
from utils.logger import get_logger

logger = get_logger(__name__)

DB_FILE = DATABASE_DIR / "chess_stats.duckdb"

ROW_STRUCT = struct.Struct("<QBB11I")

BATCH_ROWS = 5_000_000


def stream_rows():

    shard_files = sorted(Path(SHARD_DIR).glob("shard_*.bin"))

    total = 0

    for shard in shard_files:

        logger.info(f"Reading {shard}")

        with open(shard, "rb") as f:

            while True:

                data = f.read(ROW_STRUCT.size)

                if not data:
                    break

                yield ROW_STRUCT.unpack(data)

                total += 1

                if total % 10_000_000 == 0:
                    logger.info(f"Streamed {total:,} rows")


def load_shards(conn):

    cols = [[] for _ in range(14)]
    count = 0

    for row in stream_rows():

        for i, v in enumerate(row):
            cols[i].append(v)

        count += 1

        if count >= BATCH_ROWS:

            table = pa.table({
                "position_hash": cols[0],
                "rating_bucket": cols[1],
                "move_id": cols[2],
                "count": cols[3],
                "wins": cols[4],
                "draws": cols[5],
                "losses": cols[6],
                "t_0_1": cols[7],
                "t_1_3": cols[8],
                "t_3_10": cols[9],
                "t_10_30": cols[10],
                "t_30_60": cols[11],
                "t_60_180": cols[12],
                "t_180_plus": cols[13],
            })

            conn.register("tmp_table", table)

            conn.execute("""
                INSERT INTO raw_moves
                SELECT * FROM tmp_table
            """)

            cols = [[] for _ in range(14)]
            count = 0

    if count > 0:

        table = pa.table({
            "position_hash": cols[0],
            "rating_bucket": cols[1],
            "move_id": cols[2],
            "count": cols[3],
            "wins": cols[4],
            "draws": cols[5],
            "losses": cols[6],
            "t_0_1": cols[7],
            "t_1_3": cols[8],
            "t_3_10": cols[9],
            "t_10_30": cols[10],
            "t_30_60": cols[11],
            "t_60_180": cols[12],
            "t_180_plus": cols[13],
        })

        conn.register("tmp_table", table)

        conn.execute("""
            INSERT INTO raw_moves
            SELECT * FROM tmp_table
        """)


def aggregate(conn):

    logger.info("Starting aggregation")

    conn.execute("""
        INSERT INTO move_stats
        SELECT
            position_hash,
            rating_bucket,
            move_id,

            SUM(count),
            SUM(wins),
            SUM(draws),
            SUM(losses),

            SUM(t_0_1),
            SUM(t_1_3),
            SUM(t_3_10),
            SUM(t_10_30),
            SUM(t_30_60),
            SUM(t_60_180),
            SUM(t_180_plus)

        FROM raw_moves
        GROUP BY
            position_hash,
            rating_bucket,
            move_id
    """)

    logger.info("Aggregation finished")


def build_database():

    initialize_database()

    conn = duckdb.connect(str(DB_FILE))

    conn.execute("PRAGMA threads=14")

    load_shards(conn)

    aggregate(conn)

    conn.close()

    logger.info("Database build complete")


if __name__ == "__main__":
    build_database()
