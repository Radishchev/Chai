import struct
from pathlib import Path


ROW_STRUCT = struct.Struct("<QBB11I")


class ShardWriter:

    def __init__(self, path: Path):

        path.parent.mkdir(parents=True, exist_ok=True)

        self.file = open(path, "ab")

        self.write = self.file.write
        self.pack = ROW_STRUCT.pack

    def write_rows(self, rows):

        for row in rows:
            self.write(self.pack(*row))

    def close(self):

        self.file.close()
