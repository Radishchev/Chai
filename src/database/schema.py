import sqlite3
from config import DB_FILE


def initialize_database():

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS positions (
        position_hash INTEGER PRIMARY KEY
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS move_stats (
        position_hash INTEGER,
        rating_bucket INTEGER,
        move_id INTEGER,

        count INTEGER,
        wins INTEGER,
        draws INTEGER,
        losses INTEGER,

        t_0_1 INTEGER,
        t_1_3 INTEGER,
        t_3_10 INTEGER,
        t_10_30 INTEGER,
        t_30_60 INTEGER,
        t_60_180 INTEGER,
        t_180_plus INTEGER,

        PRIMARY KEY(position_hash, rating_bucket, move_id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS processed_files (
        filename TEXT PRIMARY KEY,
        games_processed INTEGER,
        date_processed TEXT
    )
    """)

    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_position_bucket
    ON move_stats(position_hash, rating_bucket)
    """)

    conn.commit()
    conn.close()
