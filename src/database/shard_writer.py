import struct
from pathlib import Path


ROW_STRUCT = struct.Struct("<QHH11I")


class ShardWriter:

    def __init__(self, path: Path):

        path.parent.mkdir(parents=True, exist_ok=True)

        self.file = open(path, "ab")

        self.write = self.file.write
        self.pack = ROW_STRUCT.pack

    def write_rows(self, rows):

        buf = bytearray()

        for row in rows:
            buf += self.pack(*row)

        self.write(buf)

    def close(self):

        self.file.close()
