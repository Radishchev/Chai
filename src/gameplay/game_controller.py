import chess

from bot.engine import BotEngine


class GameController:
    """
    Controls the chess game loop between player and bot.
    """

    def __init__(self, rating: int):

        self.board = chess.Board()
        self.bot = BotEngine(rating)

    def player_move(self, move_uci: str):

        try:
            move = chess.Move.from_uci(move_uci)
        except ValueError:
            return False, "Invalid move format"

        if move not in self.board.legal_moves:
            return False, "Illegal move"

        self.board.push(move)

        return True, None

    def bot_move(self):

        move = self.bot.choose_move(self.board)

        if move is None:
            return None

        if move not in self.board.legal_moves:
            return None

        self.board.push(move)

        return move

    def is_game_over(self):

        return self.board.is_game_over()

    def result(self):

        return self.board.result()

    def print_board(self):

        print(self.board)
