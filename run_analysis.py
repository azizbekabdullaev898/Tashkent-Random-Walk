from pathlib import Path
import argparse

from src.analysis import main


def main_cli() -> None:

    parser = argparse.ArgumentParser(
        description="Run the Tashkent Stock Exchange random-walk analysis."
    )

    parser.add_argument(
        "--workbook",
        type=Path,
        default=Path(
            "data/private/uzse_price_index_20260905.xlsx"
        ),
        help="Path to the local Excel workbook."
    )

    parser.add_argument(
        "--out",
        type=Path,
        default=Path("outputs"),
        help="Directory for aggregate statistical results."
    )

    parser.add_argument(
        "--reps",
        type=int,
        default=4999,
        help="Number of randomization replications."
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20261205,
        help="Random seed for reproducibility."
    )

    args = parser.parse_args()

    main(
        workbook=args.workbook,
        out_dir=args.out,
        reps=args.reps,
        seed=args.seed
    )


if __name__ == "__main__":
    main_cli()