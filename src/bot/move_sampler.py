import random
import math


class MoveSampler:
    """
    Chooses a move from candidate moves using probabilistic sampling.
    """

    def __init__(self, rating: int):

        self.rating = rating
        self.temperature = self._get_temperature(rating)

    def _get_temperature(self, rating: int):
        """
        Lower temperature = stronger play
        Higher temperature = more randomness
        """

        if rating < 1000:
            return 1.6
        elif rating < 1400:
            return 1.2
        elif rating < 1800:
            return 0.9
        elif rating < 2200:
            return 0.7
        else:
            return 0.5

    def _move_score(self, move):

        count = move["count"]
        wins = move["wins"]
        draws = move["draws"]

        if count == 0:
            return 0

        win_rate = (wins + 0.5 * draws) / count

        popularity = math.log(count + 1)

        score = 0.6 * popularity + 0.4 * win_rate

        return score

    def sample(self, moves):
        """
        Returns one move sampled from the candidate list.
        """

        if not moves:
            return None

        scores = []

        for move in moves:
            score = self._move_score(move)
            scores.append(score)

        # Softmax with temperature
        exp_scores = [math.exp(s / self.temperature) for s in scores]

        total = sum(exp_scores)

        probs = [s / total for s in exp_scores]

        chosen_index = random.choices(
            range(len(moves)),
            weights=probs,
            k=1,
        )[0]

        return moves[chosen_index]
