import chess
import chess.polyglot

_T = chess.polyglot.POLYGLOT_RANDOM_ARRAY


def _piece_key(piece_type: int, color: int, square: int) -> int:

    return _T[64 * (2 * (piece_type - 1) + (0 if color == chess.BLACK else 1)) + square]


def _castling_xor(castling_rights: int) -> int:
    h = 0
    if castling_rights & chess.BB_H1: h ^= _T[768]
    if castling_rights & chess.BB_A1: h ^= _T[769]
    if castling_rights & chess.BB_H8: h ^= _T[770]
    if castling_rights & chess.BB_A8: h ^= _T[771]
    return h


def _ep_xor(ep_square) -> int:
    if ep_square is None:
        return 0
    return _T[772 + chess.square_file(ep_square)]

class IncrementalHasher:

    __slots__ = ("_h",)

    def __init__(self, board: chess.Board):
        self._h: int = chess.polyglot.zobrist_hash(board)

    def before_push(self, board: chess.Board, move: chess.Move) -> int:

        pre_hash = self._h
        h        = self._h
        from_sq  = move.from_square
        to_sq    = move.to_square

        moving = board.piece_at(from_sq)
        if moving is None:       
            return pre_hash

        color    = moving.color
        pt       = moving.piece_type
        from_bb  = chess.BB_SQUARES[from_sq]
        to_bb    = chess.BB_SQUARES[to_sq]

        h ^= _castling_xor(board.castling_rights)
        h ^= _ep_xor(board.ep_square)

        h ^= _piece_key(pt, color, from_sq)

        captured = board.piece_at(to_sq)
        if captured is not None:
            h ^= _piece_key(captured.piece_type, captured.color, to_sq)

        if pt == chess.PAWN and board.ep_square == to_sq:
            ep_victim_sq = to_sq + (8 if color == chess.BLACK else -8)
            h ^= _piece_key(chess.PAWN, not color, ep_victim_sq)

        if pt == chess.KING and abs(to_sq - from_sq) == 2:
            if to_sq > from_sq:
                rook_from = from_sq + 3
                rook_to   = from_sq + 1
            else:
                rook_from = from_sq - 4
                rook_to   = from_sq - 1
            h ^= _piece_key(chess.ROOK, color, rook_from)
            h ^= _piece_key(chess.ROOK, color, rook_to)

        dest_pt = move.promotion or pt
        h ^= _piece_key(dest_pt, color, to_sq)

        h ^= _T[780]


        new_cr = board.castling_rights & ~(chess.BB_CORNERS & (from_bb | to_bb))

        if pt == chess.KING:
            if color == chess.WHITE:
                new_cr &= ~chess.BB_RANK_1
            else:
                new_cr &= ~chess.BB_RANK_8
        new_cr &= chess.BB_CORNERS

        h ^= _castling_xor(new_cr)

        if pt == chess.PAWN and abs(to_sq - from_sq) == 16:
            h ^= _T[772 + chess.square_file(to_sq)]

        self._h = h
        return pre_hash
