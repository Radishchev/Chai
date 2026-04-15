import chess
import random


class FallbackEngine:
    """
    Handles positions not present in the dataset.
    """

    def choose_move(self, board: chess.Board):

        legal_moves = list(board.legal_moves)

        if not legal_moves:
            return None

        # prefer captures or checks
        captures = []
        checks = []

        for move in legal_moves:

            if board.is_capture(move):
                captures.append(move)

            board.push(move)

            if board.is_check():
                checks.append(move)

            board.pop()

        if captures:
            return random.choice(captures)

        if checks:
            return random.choice(checks)

        return random.choice(legal_moves)
