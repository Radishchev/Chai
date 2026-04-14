def encode_move(move):

    from_sq = move.from_square
    to_sq = move.to_square
    promo = move.promotion if move.promotion else 0

    move_id = (from_sq << 10) | (to_sq << 4) | promo

    return move_id
