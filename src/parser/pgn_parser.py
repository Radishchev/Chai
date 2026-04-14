import re
from chess_logic.time_utils import parse_clock, time_bucket


RESULT_SET = frozenset(("1-0", "0-1", "1/2-1/2", "*"))

HEADER_RE = re.compile(r'^\[(\w+)\s+"([^"]*)"\]')
MOVE_NUM_RE = re.compile(r"\d+\.+")
TOKEN_RE = re.compile(r"\{[^}]*\}|\S+")


def read_games(stream):

    game = []
    append = game.append

    for line in stream:

        if line.startswith("[Event ") and game:

            yield "".join(game)

            game = []
            append = game.append

        append(line)

    if game:
        yield "".join(game)


def parse_headers(game_text: str):

    headers = {}

    for line in game_text.split("\n"):

        if not line.startswith("["):
            break

        m = HEADER_RE.match(line)

        if m:
            headers[m.group(1)] = m.group(2)

    return headers


def extract_moves(game_text: str):

    sep = game_text.find("\n\n")

    move_text = game_text[sep:] if sep != -1 else game_text

    tokens = TOKEN_RE.findall(move_text)

    results = []

    n = len(tokens)
    i = 0

    while i < n:

        tok = tokens[i]

        if tok.startswith("{"):
            i += 1
            continue

        if MOVE_NUM_RE.fullmatch(tok):
            i += 1
            continue

        if tok in RESULT_SET:
            break

        san = tok.rstrip("+#!?")

        if not san:
            i += 1
            continue

        tb = None

        if i + 1 < n and tokens[i + 1].startswith("{"):

            clock_secs = parse_clock(tokens[i + 1])
            tb = time_bucket(clock_secs)

            i += 2

        else:
            i += 1

        results.append((san, tb))

    return results
