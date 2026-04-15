import duckdb
from config import DB_FILE


class PositionLookup:

    def __init__(self):

        self.conn = duckdb.connect(str(DB_FILE), read_only=True)

    def get_moves(self, position_hash, rating_bucket):

        query = """
        SELECT
            move_id,
            count,
            wins,
            draws,
            losses,
            t_0_1,
            t_1_3,
            t_3_10,
            t_10_30,
            t_30_60,
            t_60_180,
            t_180_plus
        FROM move_stats
        WHERE position_hash = ?
        AND rating_bucket = ?
        """

        rows = self.conn.execute(
            query,
            [position_hash, rating_bucket]
        ).fetchall()

        moves = []

        for r in rows:

            moves.append({
                "move_id": r[0],
                "count": r[1],
                "wins": r[2],
                "draws": r[3],
                "losses": r[4],
                "time_buckets": r[5:]
            })

        return moves
