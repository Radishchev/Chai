class Aggregator:

    __slots__ = ("data",)

    def __init__(self):
        self.data = {}

    def update(
        self,
        pos: int,
        bucket: int,
        move: int,
        result: str | None,
        time_bucket: int | None,
    ) -> None:

        # packed key
        key = (pos << 16) | (bucket << 8) | move

        stats = self.data.get(key)

        if stats is None:
            stats = [0] * 11
            self.data[key] = stats

        stats[0] += 1

        if result == "1-0":
            stats[1] += 1
        elif result == "0-1":
            stats[3] += 1
        else:
            stats[2] += 1

        if time_bucket is not None:
            stats[4 + time_bucket] += 1

    def flush(self):

        rows = []

        for key, stats in self.data.items():

            move = key & 0xFF
            bucket = (key >> 8) & 0xFF
            pos = key >> 16

            rows.append((pos, bucket, move, *stats))

        self.data.clear()

        return rows
