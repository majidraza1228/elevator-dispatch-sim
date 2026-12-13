from __future__ import annotations
from typing import List
from .models import Passenger, Request, SimConfig


class RequestFeed:
    def __init__(self, requests: List[Request], config: SimConfig):
        self._sorted = sorted(requests, key=lambda r: r.time)
        self._cursor = 0
        self.config = config
        self.skipped: List[str] = []

    def release(self, t: int) -> List[Passenger]:
        passengers = []
        while self._cursor < len(self._sorted):
            r = self._sorted[self._cursor]
            if r.time > t:
                break
            self._cursor += 1
            if not self._valid(r):
                self.skipped.append(r.id)
                continue
            passengers.append(Passenger(
                id=r.id,
                request_tick=r.time,
                source=r.source,
                dest=r.dest,
            ))
        return passengers

    def exhausted(self) -> bool:
        return self._cursor >= len(self._sorted)

    def _valid(self, r: Request) -> bool:
        if r.source == r.dest:
            return False
        if not (1 <= r.source <= self.config.n_floors):
            return False
        if not (1 <= r.dest <= self.config.n_floors):
            return False
        return True
