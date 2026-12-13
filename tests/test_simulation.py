import pytest
import tempfile
import os
from elevator import SimConfig, Request, run_simulation
from elevator.models import Passenger
from elevator.elevator import Elevator
from elevator.scheduler import Scheduler


def make_config(**kwargs):
    defaults = dict(n_floors=100, n_elevators=2, capacity=8, start_floor=1)
    defaults.update(kwargs)
    return SimConfig(**defaults)


def run(requests, **cfg_kwargs):
    config = make_config(**cfg_kwargs)
    with tempfile.TemporaryDirectory() as d:
        pos = os.path.join(d, "positions.csv")
        summ = os.path.join(d, "summary.txt")
        return run_simulation(requests, config, positions_path=pos, summary_path=summ)


# --- input validation ---

def test_simconfig_rejects_bad_floors():
    with pytest.raises(ValueError):
        SimConfig(n_floors=1)


def test_simconfig_rejects_zero_capacity():
    with pytest.raises(ValueError):
        SimConfig(capacity=0)


def test_feed_skips_same_floor():
    r = [Request("a", 0, 5, 5)]
    result = run(r)
    assert "a" in result.skipped
    assert result.passengers == []


def test_feed_skips_out_of_range():
    r = [Request("a", 0, 0, 5), Request("b", 0, 5, 101)]
    result = run(r, n_floors=100)
    assert set(result.skipped) == {"a", "b"}


# --- movement ---

def test_one_floor_per_tick():
    e = Elevator(1, start_floor=1, capacity=8)
    p = Passenger("x", 0, 1, 3)
    p.assign(1)
    e.assign_passenger(p)
    e.load_passengers(0)
    start = e.floor
    e.move()
    assert abs(e.floor - start) == 1


def test_capacity_enforced():
    e = Elevator(1, start_floor=1, capacity=2)
    for i in range(4):
        p = Passenger(str(i), 0, 1, 10)
        p.assign(1)
        e.assign_passenger(p)
    e.load_passengers(0)
    assert e.load == 2  # only 2 boarded


# --- PDF sample ---

def test_pdf_sample():
    requests = [
        Request("passenger1", 0, 1, 51),
        Request("passenger2", 0, 1, 37),
        Request("passenger3", 10, 20, 1),
    ]
    result = run(requests, n_floors=100, n_elevators=2, capacity=8)
    by_id = {p.id: p for p in result.passengers}

    assert by_id["passenger1"].wait_time == 0
    assert by_id["passenger1"].total_time == 50
    assert by_id["passenger2"].wait_time == 0
    assert by_id["passenger2"].total_time == 36
    assert by_id["passenger3"].wait_time == 19
    assert by_id["passenger3"].total_time == 38


# --- invariants ---

def test_all_passengers_delivered():
    requests = [Request(f"p{i}", i % 5, (i % 9) + 1, (i % 7) + 2) for i in range(20)]
    result = run(requests, n_floors=20, n_elevators=3, capacity=4)
    assert all(p.delivered for p in result.passengers)


def test_total_equals_wait_plus_travel():
    requests = [Request(f"p{i}", 0, 1, i + 2) for i in range(5)]
    result = run(requests, n_floors=20)
    for p in result.passengers:
        assert p.total_time == p.wait_time + p.travel_time


def test_positions_log_one_row_per_tick():
    import csv as _csv
    requests = [Request("p1", 0, 1, 5)]
    config = make_config(n_floors=10, n_elevators=1)
    with tempfile.TemporaryDirectory() as d:
        pos = os.path.join(d, "positions.csv")
        result = run_simulation(requests, config, positions_path=pos, summary_path=os.path.join(d, "s.txt"))
        with open(pos) as f:
            rows = list(_csv.DictReader(f))
        assert len(rows) == result.n_ticks + 1  # tick 0 .. n_ticks inclusive


# --- stress test ---

def test_stress():
    import random
    rng = random.Random(42)
    requests = [
        Request(f"p{i}", rng.randint(0, 50), rng.randint(1, 100), rng.randint(1, 100))
        for i in range(500)
    ]
    result = run(requests, n_floors=100, n_elevators=10, capacity=10)
    delivered = [p for p in result.passengers if p.delivered]
    assert len(delivered) + len(result.skipped) == 500
