from pipeline.dataset_processor import process_dataset
from config import DATASET_DIR


def main():

    dataset = DATASET_DIR / "lichess_db_standard_rated_2017-05.pgn.zst"

    process_dataset(dataset)


if __name__ == "__main__":
    main()
