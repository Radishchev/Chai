import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path

PARQUET_BUFFER_ROWS = 500_000


class ParquetWriter:

    def __init__(self, path: Path):

        path.parent.mkdir(parents=True, exist_ok=True)

        self.path = path
        self.writer = None
        self.buffer = []

    def _flush_buffer(self):

        if not self.buffer:
            return

        cols = list(zip(*self.buffer))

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

        if self.writer is None:
            self.writer = pq.ParquetWriter(self.path, table.schema)

        self.writer.write_table(table)

        self.buffer.clear()

    def write_rows(self, rows):

        self.buffer.extend(rows)

        if len(self.buffer) >= PARQUET_BUFFER_ROWS:
            self._flush_buffer()

    def close(self):

        self._flush_buffer()

        if self.writer is not None:
            self.writer.close()
