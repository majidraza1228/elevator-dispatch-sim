from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Direction(Enum):
    UP = "UP"
    DOWN = "DOWN"
    IDLE = "IDLE"


@dataclass(frozen=True)
class SimConfig:
    n_floors: int = 10
    n_elevators: int = 2
    capacity: int = 8
    start_floor: int = 1

    def __post_init__(self):
        if self.n_floors < 2:
            raise ValueError("n_floors must be >= 2")
        if self.n_elevators < 1:
            raise ValueError("n_elevators must be >= 1")
        if self.capacity < 1:
            raise ValueError("capacity must be >= 1")
        if not (1 <= self.start_floor <= self.n_floors):
            raise ValueError("start_floor out of range")


@dataclass
class Request:
    id: str
    time: int
    source: int
    dest: int


@dataclass
class Passenger:
    id: str
    request_tick: int
    source: int
    dest: int
    assigned_car: Optional[int] = field(default=None)
    pickup_tick: Optional[int] = field(default=None)
    dropoff_tick: Optional[int] = field(default=None)

    def assign(self, car_id: int) -> None:
        if self.assigned_car is not None:
            raise RuntimeError(f"Passenger {self.id} already assigned to car {self.assigned_car}")
        self.assigned_car = car_id

    @property
    def wait_time(self) -> int:
        return self.pickup_tick - self.request_tick

    @property
    def travel_time(self) -> int:
        return self.dropoff_tick - self.pickup_tick

    @property
    def total_time(self) -> int:
        return self.dropoff_tick - self.request_tick

    @property
    def delivered(self) -> bool:
        return self.dropoff_tick is not None
