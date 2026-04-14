import sqlite3
from config import DB_FILE

_CHECKPOINT_EVERY = 10


class DBWriter:

    def __init__(self):
        self.conn = sqlite3.connect(str(DB_FILE))
        cur = self.conn.cursor()
        cur.execute("PRAGMA journal_mode    = WAL")
        cur.execute("PRAGMA synchronous     = NORMAL")
        cur.execute("PRAGMA cache_size      = -262144")   # 256 MB page cache
        cur.execute("PRAGMA temp_store      = MEMORY")
        cur.execute("PRAGMA wal_autocheckpoint = 10000")
        cur.execute("PRAGMA mmap_size = 30000000000")
        self._batch_count = 0

    _UPSERT = """
        INSERT INTO move_stats
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(position_hash, rating_bucket, move_id)
        DO UPDATE SET
            count      = count      + excluded.count,
            wins       = wins       + excluded.wins,
            draws      = draws      + excluded.draws,
            losses     = losses     + excluded.losses,
            t_0_1      = t_0_1      + excluded.t_0_1,
            t_1_3      = t_1_3      + excluded.t_1_3,
            t_3_10     = t_3_10     + excluded.t_3_10,
            t_10_30    = t_10_30    + excluded.t_10_30,
            t_30_60    = t_30_60    + excluded.t_30_60,
            t_60_180   = t_60_180   + excluded.t_60_180,
            t_180_plus = t_180_plus + excluded.t_180_plus
    """

    def write_batch(self, rows: list) -> None:
        cur = self.conn.cursor()
        cur.execute("BEGIN")
        cur.executemany(self._UPSERT, rows)
        self.conn.commit()

        self._batch_count += 1
        if self._batch_count % _CHECKPOINT_EVERY == 0:
            self.conn.execute("PRAGMA wal_checkpoint(PASSIVE)")

    
    def close(self) -> None:
        self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        self.conn.close()
