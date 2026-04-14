def read_games(stream):
    
    game: list[str] = []
    append = game.append   # local ref — avoids attribute lookup in tight loop

    for line in stream:
        if line.startswith("[Event ") and game:
            yield "".join(game)
            game = []
            append = game.append
        append(line)

    if game:
        yield "".join(game)
