from config import RATING_BUCKET_SIZE


def get_rating_bucket(rating):
    """
    Convert rating string to bucket.
    Returns None if rating is invalid.
    """

    try:
        rating = int(rating)
    except (ValueError, TypeError):
        return None

    bucket = (rating // RATING_BUCKET_SIZE) * RATING_BUCKET_SIZE

    return bucket
