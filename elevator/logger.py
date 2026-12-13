from __future__ import annotations
import csv
import statistics
from pathlib import Path
from typing import List, TextIO
from .elevator import Elevator
from .models import Passenger


class PositionLogger:
    def __init__(self, path: str, elevator_ids: List[int]):
        self._path = path
        self._fh: TextIO = open(path, "w", newline="")
        headers = ["time"] + [f"E{i}" for i in elevator_ids]
        self._writer = csv.writer(self._fh)
        self._writer.writerow(headers)

    def log(self, t: int, elevators: List[Elevator]) -> None:
        self._writer.writerow([t] + [e.floor for e in elevators])

    def close(self) -> None:
        self._fh.close()


class Stats:
    def __init__(self, passengers: List[Passenger], elevators: List[Elevator], n_ticks: int):
        self.passengers = passengers
        self.elevators = elevators
        self.n_ticks = n_ticks

    def _fmt(self, values: List[float], label: str) -> str:
        if not values:
            return f"{label}: no data"
        p95 = sorted(values)[int(len(values) * 0.95)]
        return (
            f"{label}: "
            f"min={min(values):.1f}  max={max(values):.1f}  "
            f"avg={statistics.mean(values):.1f}  "
            f"median={statistics.median(values):.1f}  "
            f"p95={p95:.1f}"
        )

    def report(self) -> str:
        wait = [p.wait_time for p in self.passengers]
        travel = [p.travel_time for p in self.passengers]
        total = [p.total_time for p in self.passengers]

        lines = [
            "=== Passenger statistics ===",
            self._fmt(wait, "Wait  "),
            self._fmt(travel, "Travel"),
            self._fmt(total, "Total "),
            "",
            "=== Elevator statistics ===",
        ]
        for e in self.elevators:
            lines.append(
                f"  E{e.id}: trips={e.trips}  idle_ticks={e.idle_ticks}  "
                f"full_arrivals={e.full_arrivals}"
            )
        lines.append(f"\nTotal simulation ticks: {self.n_ticks}")
        return "\n".join(lines)

    def save(self, path: str) -> None:
        Path(path).write_text(self.report())
