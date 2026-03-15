import re
from config import TIME_BUCKETS

CLOCK_PATTERN = re.compile(r"\[%clk ([0-9:]+)\]")


def parse_clock(comment):
    """
    Extract clock time from PGN comment.
    Returns seconds or None.
    """

    if not comment:
        return None

    m = CLOCK_PATTERN.search(comment)

    if not m:
        return None

    clock = m.group(1)
    parts = clock.split(":")

    if len(parts) == 3:
        h, m, s = parts
    else:
        h = 0
        m, s = parts

    return int(h) * 3600 + int(m) * 60 + int(s)


def time_bucket(seconds):

    if seconds is None:
        return None

    for i,(low,high) in enumerate(TIME_BUCKETS):

        if high is None:
            if seconds >= low:
                return i
        else:
            if low <= seconds < high:
                return i

    return None