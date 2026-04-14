import duckdb
from config import DB_FILE



class DBWriter:

    def __init__(self):

        self.conn = duckdb.connect(str(DB_FILE))

        self.buffer = []

        self.insert_sql = """
            INSERT INTO raw_moves
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

    def write_batch(self, rows):

        self.buffer.extend(rows)

        if len(self.buffer) >= 500000:
            self.flush()

    def flush(self):

        if not self.buffer:
            return

        self.conn.executemany(self.insert_sql, self.buffer)

        self.buffer.clear()

    def close(self):

        self.flush()
        self.conn.close()
