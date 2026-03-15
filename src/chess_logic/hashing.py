import chess.polyglot


def get_position_hash(board):
    """
    Returns a SQLite-safe signed 64-bit hash.
    """

    h = chess.polyglot.zobrist_hash(board)

    return h & 0x7FFFFFFFFFFFFFFF
