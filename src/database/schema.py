import duckdb
from config import DB_FILE


def initialize_database():

    conn = duckdb.connect(str(DB_FILE))

    conn.execute("""
        CREATE TABLE IF NOT EXISTS move_stats (
            position_hash  BIGINT,
            rating_bucket  INTEGER,
            move_id        INTEGER,

            count          BIGINT,
            wins           BIGINT,
            draws          BIGINT,
            losses         BIGINT,

            t_0_1          BIGINT,
            t_1_3          BIGINT,
            t_3_10         BIGINT,
            t_10_30        BIGINT,
            t_30_60        BIGINT,
            t_60_180       BIGINT,
            t_180_plus     BIGINT
        )
    """)

    conn.close()
