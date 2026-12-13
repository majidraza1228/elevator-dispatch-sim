from __future__ import annotations
from typing import List
from .elevator import Elevator
from .models import Passenger


class Scheduler:
    def assign(self, passenger: Passenger, elevators: List[Elevator], t: int) -> int:
        best_id = None
        best_cost = float("inf")
        travel = abs(passenger.dest - passenger.source)

        for e in elevators:
            wait = e.estimated_wait(passenger.source, passenger.dest, t)
            penalty = e.capacity_penalty()
            cost = wait + travel + penalty
            if cost < best_cost or (cost == best_cost and (best_id is None or e.id < best_id)):
                best_cost = cost
                best_id = e.id

        return best_id
