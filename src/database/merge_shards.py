import struct
from pathlib import Path
from collections import defaultdict

from src.database.schema import initialize_database
from src.database.db_writer import DBWriter
from src.config import SHARD_DIR

ROW_STRUCT = struct.Struct("<QBB11I")


def merge():

    initialize_database()

    db = DBWriter()

    agg = defaultdict(lambda: [0]*11)

    shard_files = sorted(Path(SHARD_DIR).glob("shard_*.bin"))

    for shard in shard_files:

        print(f"Reading {shard}")

        with open(shard, "rb") as f:

            while True:

                data = f.read(ROW_STRUCT.size)

                if not data:
                    break

                pos, bucket, move, *stats = ROW_STRUCT.unpack(data)

                key = (pos, bucket, move)

                cur = agg[key]

                for i in range(11):
                    cur[i] += stats[i]

    rows = []

    for (pos, bucket, move), stats in agg.items():

        rows.append((pos, bucket, move, *stats))

    print("Writing rows to database...")

    db.write_batch(rows)

    db.close()

    print("Done.")
    

if __name__ == "__main__":
    merge()
