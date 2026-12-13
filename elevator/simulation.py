from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List
from .elevator import Elevator
from .feed import RequestFeed
from .logger import PositionLogger, Stats
from .models import Passenger, Request, SimConfig
from .scheduler import Scheduler


@dataclass
class Result:
    passengers: List[Passenger]
    elevators: List[Elevator]
    n_ticks: int
    skipped: List[str] = field(default_factory=list)


def run_simulation(
    requests: List[Request],
    config: SimConfig,
    positions_path: str = "positions.csv",
    summary_path: str = "summary.txt",
) -> Result:
    elevators = [
        Elevator(i + 1, config.start_floor, config.capacity)
        for i in range(config.n_elevators)
    ]
    elevator_map: Dict[int, Elevator] = {e.id: e for e in elevators}

    feed = RequestFeed(requests, config)
    scheduler = Scheduler()
    all_passengers: List[Passenger] = []

    pos_logger = PositionLogger(positions_path, [e.id for e in elevators])
    t = 0

    while True:
        # 1. Release new requests
        new_passengers = feed.release(t)
        all_passengers.extend(new_passengers)

        # 2. Assign each new passenger
        for p in new_passengers:
            car_id = scheduler.assign(p, elevators, t)
            p.assign(car_id)
            elevator_map[car_id].assign_passenger(p)

        # 3. Unload at current floor
        for e in elevators:
            e.unload(t)

        # 4. Load waiting passengers
        for e in elevators:
            e.load_passengers(t)

        # 5. Log positions
        pos_logger.log(t, elevators)

        # 6. Check termination: feed done and all passengers delivered
        if feed.exhausted() and all(p.delivered for p in all_passengers):
            break

        # 7. Move each elevator
        for e in elevators:
            e.move()

        t += 1

    pos_logger.close()
    stats = Stats(all_passengers, elevators, t)
    stats.save(summary_path)
    print(stats.report())

    return Result(
        passengers=all_passengers,
        elevators=elevators,
        n_ticks=t,
        skipped=feed.skipped,
    )
