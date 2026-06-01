"""Generate data, initialize the database, and train models."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from utils import database  # noqa: E402
from utils.dataset_generator import ensure_dataset  # noqa: E402
from utils.prediction import train_models  # noqa: E402


def main() -> None:
    """Bootstrap all runtime artifacts."""

    dataframe = ensure_dataset(PROJECT_ROOT / "data" / "tickets.csv", records=660)
    metrics = train_models(dataframe)
    conn = database.init_db(seed_dataset=True)
    count = database.ticket_count(conn)
    conn.close()

    print(f"Dataset records: {len(dataframe)}")
    print(f"Database tickets: {count}")
    for target, details in metrics["targets"].items():
        print(f"{target}: {details['best_model']} accuracy={details['accuracy']:.3f}")


if __name__ == "__main__":
    main()

