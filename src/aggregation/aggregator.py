class Aggregator:

    __slots__ = ("data",)

    def __init__(self):
        self.data: dict = {}

    def update(
        self,
        pos: int,
        bucket: int,
        move: int,
        result: str | None,
        time_bucket: int | None,
    ) -> None:
        key = (pos, bucket, move)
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
            stats[2] += 1   # draw or unknown

        if time_bucket is not None:
            stats[4 + time_bucket] += 1

    def flush(self) -> list[tuple]:
   
        rows = [
            (pos, bucket, move, *stats)
            for (pos, bucket, move), stats in self.data.items()
        ]
        self.data.clear()
        return rows
