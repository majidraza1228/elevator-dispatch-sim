from __future__ import annotations
import argparse
import csv
import sys
from .models import Request, SimConfig
from .simulation import run_simulation


def load_requests(path: str) -> list[Request]:
    requests = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            requests.append(Request(
                id=row["id"],
                time=int(row["time"]),
                source=int(row["source"]),
                dest=int(row["dest"]),
            ))
    return requests


def main() -> None:
    parser = argparse.ArgumentParser(description="Elevator system simulation")
    parser.add_argument("requests", help="Path to requests CSV")
    parser.add_argument("--floors", type=int, default=100)
    parser.add_argument("--elevators", type=int, default=2)
    parser.add_argument("--capacity", type=int, default=8)
    parser.add_argument("--start-floor", type=int, default=1)
    parser.add_argument("--output-dir", default=None,
                        help="Save positions.csv and summary.txt into this folder (created if needed)")
    parser.add_argument("--positions-out", default="positions.csv")
    parser.add_argument("--summary-out", default="summary.txt")
    args = parser.parse_args()

    # --output-dir overrides the individual file flags
    if args.output_dir:
        import os
        os.makedirs(args.output_dir, exist_ok=True)
        positions_path = os.path.join(args.output_dir, "positions.csv")
        summary_path   = os.path.join(args.output_dir, "summary.txt")
    else:
        positions_path = args.positions_out
        summary_path   = args.summary_out

    config = SimConfig(
        n_floors=args.floors,
        n_elevators=args.elevators,
        capacity=args.capacity,
        start_floor=args.start_floor,
    )

    requests = load_requests(args.requests)
    result = run_simulation(
        requests,
        config,
        positions_path=positions_path,
        summary_path=summary_path,
    )

    if result.skipped:
        print(f"\nSkipped invalid requests: {result.skipped}", file=sys.stderr)


if __name__ == "__main__":
    main()
