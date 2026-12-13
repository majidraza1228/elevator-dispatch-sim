from __future__ import annotations
import bisect
from collections import defaultdict, deque
from typing import Dict, List, Optional
from .models import Direction, Passenger


class Elevator:
    def __init__(self, eid: int, start_floor: int, capacity: int):
        self.id = eid
        self.floor = start_floor
        self.capacity = capacity
        self.direction = Direction.IDLE

        # waiting[floor] = deque of passengers assigned here but not yet boarded
        self.waiting: Dict[int, deque] = defaultdict(deque)
        # on_board[dest_floor] = list of passengers currently riding
        self.on_board: Dict[int, list] = defaultdict(list)
        self.load = 0

        # sorted list of floors this car must visit
        self._stops: List[int] = []

        # stats
        self.trips = 0
        self.idle_ticks = 0
        self.full_arrivals = 0

    # ------------------------------------------------------------------
    # Stop management
    # ------------------------------------------------------------------

    def add_stop(self, floor: int) -> None:
        if floor not in self._stops:
            bisect.insort(self._stops, floor)

    def remove_stop(self, floor: int) -> None:
        try:
            self._stops.remove(floor)
        except ValueError:
            pass

    def has_stops(self) -> bool:
        return bool(self._stops)

    # ------------------------------------------------------------------
    # Boarding / alighting
    # ------------------------------------------------------------------

    def assign_passenger(self, p: Passenger) -> None:
        self.waiting[p.source].append(p)
        self.add_stop(p.source)
        # dest stop is added when the passenger boards, not here — adding it now
        # would let it be incorrectly removed if the elevator passes through the
        # dest floor before picking the passenger up.

    def unload(self, t: int) -> List[Passenger]:
        delivered = self.on_board.pop(self.floor, [])
        for p in delivered:
            p.dropoff_tick = t
            self.load -= 1
            self.trips += 1
        if delivered and not self.waiting.get(self.floor):
            self.remove_stop(self.floor)
        return delivered

    def load_passengers(self, t: int) -> None:
        queue = self.waiting.get(self.floor)
        if not queue:
            return
        # In destination dispatch, assignment is permanent — load any waiting
        # passenger at this floor regardless of current travel direction.
        boarded = []
        remaining = deque()
        for p in queue:
            if self.load < self.capacity:
                p.pickup_tick = t
                self.on_board[p.dest].append(p)
                self.load += 1
                self.add_stop(p.dest)
                boarded.append(p)
            else:
                remaining.append(p)

        if remaining and self.load >= self.capacity:
            self.full_arrivals += 1

        if remaining:
            self.waiting[self.floor] = remaining
        else:
            self.waiting.pop(self.floor, None)
            # remove pickup stop only if no one is still waiting here
            if not self.waiting.get(self.floor):
                self.remove_stop(self.floor)

    # ------------------------------------------------------------------
    # Movement (LOOK)
    # ------------------------------------------------------------------

    def move(self) -> None:
        if not self.has_stops():
            self.direction = Direction.IDLE
            self.idle_ticks += 1
            return

        stops_above = [s for s in self._stops if s > self.floor]
        stops_below = [s for s in self._stops if s < self.floor]

        if self.direction == Direction.UP:
            if stops_above:
                self.floor += 1
            elif stops_below:
                self.direction = Direction.DOWN
                self.floor -= 1
            else:
                self.direction = Direction.IDLE
        elif self.direction == Direction.DOWN:
            if stops_below:
                self.floor -= 1
            elif stops_above:
                self.direction = Direction.UP
                self.floor += 1
            else:
                self.direction = Direction.IDLE
        else:  # IDLE — pick a direction
            if stops_above:
                self.direction = Direction.UP
                self.floor += 1
            else:
                self.direction = Direction.DOWN
                self.floor -= 1

    # ------------------------------------------------------------------
    # Cost estimate for the scheduler
    # ------------------------------------------------------------------

    def estimated_wait(self, source: int, dest: int, t: int) -> float:
        """Floors to reach `source` given the current sweep direction."""
        if self.direction == Direction.IDLE or not self.has_stops():
            return abs(self.floor - source)

        going_up = dest > source

        if self.direction == Direction.UP:
            if going_up and source >= self.floor:
                return source - self.floor
            # must finish up sweep then come down
            top = max(self._stops)
            return (top - self.floor) + (top - source)

        else:  # DOWN
            if not going_up and source <= self.floor:
                return self.floor - source
            bottom = min(self._stops)
            return (self.floor - bottom) + (source - bottom)

    def capacity_penalty(self) -> float:
        return 1e9 if self.load >= self.capacity else 0.0
