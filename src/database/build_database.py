import duckdb
from pathlib import Path

from config import SHARD_DIR, DB_FILE
from database.schema import initialize_database
from utils.logger import get_logger


logger = get_logger(__name__)



def build_database():

    logger.info("Initializing DuckDB database")

    initialize_database()

    conn = duckdb.connect(str(DB_FILE))

    # use all CPU threads
    conn.execute("PRAGMA threads=16")

    shard_pattern = str(Path(SHARD_DIR) / "shard_*.parquet")

    logger.info("Building move_stats table from parquet shards")

    conn.execute(f"""
        INSERT INTO move_stats
        SELECT
            position_hash,
            rating_bucket,
            move_id,

            SUM(count)      AS count,
            SUM(wins)       AS wins,
            SUM(draws)      AS draws,
            SUM(losses)     AS losses,

            SUM(t_0_1)      AS t_0_1,
            SUM(t_1_3)      AS t_1_3,
            SUM(t_3_10)     AS t_3_10,
            SUM(t_10_30)    AS t_10_30,
            SUM(t_30_60)    AS t_30_60,
            SUM(t_60_180)   AS t_60_180,
            SUM(t_180_plus) AS t_180_plus

        FROM read_parquet('{shard_pattern}')

        GROUP BY
            position_hash,
            rating_bucket,
            move_id
    """)

    conn.close()

    logger.info("DuckDB database build complete")


if __name__ == "__main__":
    build_database()
