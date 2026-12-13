"""
Demo scenarios — run any one with:
    python3 scenarios.py <name>

Available: base, rush, capacity, single, stress, express, compare
"""
import csv, random, sys, os, tempfile
from elevator.models import SimConfig, Request
from elevator.simulation import run_simulation

SCENARIOS = {}

def scenario(name):
    def wrap(fn):
        SCENARIOS[name] = fn
        return fn
    return wrap


# ------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------

def _run(requests, config, label, scenario_name="run"):
    out_dir = os.path.join("outputs", scenario_name)
    os.makedirs(out_dir, exist_ok=True)
    pos  = os.path.join(out_dir, "positions.csv")
    summ = os.path.join(out_dir, "summary.txt")

    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"  {len(requests)} passengers · {config.n_elevators} elevators · "
          f"{config.n_floors} floors · cap {config.capacity}")
    print('='*60)

    result = run_simulation(requests, config, positions_path=pos, summary_path=summ)
    if result.skipped:
        print(f"  Skipped invalid rows: {result.skipped}")
    print(f"\n  → outputs/  {scenario_name}/")
    print(f"               ├── positions.csv")
    print(f"               └── summary.txt")
    return result


def _csv_requests(rows):
    return [Request(id=r[1], time=r[0], source=r[2], dest=r[3]) for r in rows]


# ------------------------------------------------------------------
# SCENARIO 1 — Base (PDF sample)
# ------------------------------------------------------------------
@scenario("base")
def base():
    """The exact PDF worked example — 3 passengers, 2 elevators."""
    requests = _csv_requests([
        (0,  "passenger1", 1,  51),
        (0,  "passenger2", 1,  37),
        (10, "passenger3", 20, 1),
    ])
    config = SimConfig(n_floors=100, n_elevators=2, capacity=8)
    _run(requests, config, "Base — PDF Sample", "base")


# ------------------------------------------------------------------
# SCENARIO 2 — Morning rush (staggered arrivals from lobby floors)
# ------------------------------------------------------------------
@scenario("rush")
def rush():
    """
    20 passengers arriving in waves from floors 1-3, going to upper floors.
    Realistic lobby rush — shows elevators splitting load.
    Note: if ALL passengers share the exact same source floor at the same tick,
    tie-breaking assigns them all to E1 (a known greedy-assignment limitation).
    """
    rng = random.Random(1)
    requests = _csv_requests([
        (rng.randint(0, 5), f"p{i}", rng.randint(1, 3), rng.randint(10, 50))
        for i in range(20)
    ])
    config = SimConfig(n_floors=50, n_elevators=3, capacity=8)
    _run(requests, config, "Morning Rush — Lobby UP traffic", "rush")


# ------------------------------------------------------------------
# SCENARIO 3 — Capacity pressure (small cars, staggered passengers)
# ------------------------------------------------------------------
@scenario("capacity")
def capacity():
    """
    12 passengers arriving in waves, elevators with capacity 3.
    Forces multiple boarding passes — shows full_arrivals counter go up.
    """
    requests = _csv_requests([
        (0,  "a1", 1, 8), (0,  "a2", 1, 6), (0,  "a3", 1, 9),
        (0,  "a4", 1, 5), (0,  "a5", 1, 7), (0,  "a6", 1, 4),
        (5,  "b1", 2, 9), (5,  "b2", 2, 7), (5,  "b3", 2, 5),
        (10, "c1", 3, 8), (10, "c2", 3, 6), (10, "c3", 3, 4),
    ])
    config = SimConfig(n_floors=10, n_elevators=2, capacity=3)
    _run(requests, config, "Capacity Pressure — cap=3, waves", "capacity")


# ------------------------------------------------------------------
# SCENARIO 4 — Single elevator (worst case)
# ------------------------------------------------------------------
@scenario("single")
def single():
    """1 elevator serving 5 spread-out passengers — shows LOOK sweeping."""
    requests = _csv_requests([
        (0,  "p1", 1,  10),
        (0,  "p2", 1,  5),
        (0,  "p3", 8,  2),
        (5,  "p4", 3,  9),
        (10, "p5", 6,  1),
    ])
    config = SimConfig(n_floors=10, n_elevators=1, capacity=8)
    _run(requests, config, "Single Elevator — LOOK sweep visible", "single")


# ------------------------------------------------------------------
# SCENARIO 5 — Stress (500 random passengers)
# ------------------------------------------------------------------
@scenario("stress")
def stress():
    """500 random passengers, 10 elevators, 100 floors."""
    rng = random.Random(99)
    requests = _csv_requests([
        (rng.randint(0, 50), f"p{i}", rng.randint(1, 100), rng.randint(1, 100))
        for i in range(500)
    ])
    config = SimConfig(n_floors=100, n_elevators=10, capacity=10)
    _run(requests, config, "Stress — 500 passengers", "stress")


# ------------------------------------------------------------------
# SCENARIO 6 — Compare 1 vs 3 vs 5 elevators (same input)
# ------------------------------------------------------------------
@scenario("compare")
def compare():
    """Same 30 passengers, different elevator counts — shows scaling."""
    rng = random.Random(7)
    rows = [
        (rng.randint(0, 20), f"p{i}", rng.randint(1, 20), rng.randint(1, 20))
        for i in range(30)
    ]

    out_dir = os.path.join("outputs", "compare")
    os.makedirs(out_dir, exist_ok=True)

    print(f"\n{'='*60}")
    print("  Compare — same 30 passengers, different elevator counts")
    print('='*60)

    import statistics
    summary_lines = ["elevators | avg_wait | max_wait | avg_total | ticks", "-"*52]
    for n_e in [1, 2, 3, 5]:
        config = SimConfig(n_floors=20, n_elevators=n_e, capacity=8)
        with tempfile.TemporaryDirectory() as d:
            result = run_simulation(
                _csv_requests(rows), config,
                positions_path=os.path.join(d, "p.csv"),
                summary_path=os.path.join(d, "s.txt"),
            )
        waits  = [p.wait_time  for p in result.passengers]
        totals = [p.total_time for p in result.passengers]
        if waits:
            line = (f"  {n_e} elevator(s):  "
                    f"avg_wait={statistics.mean(waits):.1f}  "
                    f"max_wait={max(waits)}  "
                    f"avg_total={statistics.mean(totals):.1f}  "
                    f"ticks={result.n_ticks}")
            print(line)
            summary_lines.append(
                f"{n_e:9} | {statistics.mean(waits):8.1f} | {max(waits):8} | "
                f"{statistics.mean(totals):9.1f} | {result.n_ticks}"
            )

    summary_path = os.path.join(out_dir, "summary.txt")
    with open(summary_path, "w") as f:
        f.write("\n".join(summary_lines))
    print(f"\n  → outputs/compare/")
    print(f"               └── summary.txt")


# ------------------------------------------------------------------
# SCENARIO 7 — Staggered arrivals (shows no-peeking)
# ------------------------------------------------------------------
@scenario("staggered")
def staggered():
    """Passengers arrive at different times — highlights no-peeking rule."""
    requests = _csv_requests([
        (0,  "early1",  1, 10),
        (0,  "early2",  1,  8),
        (15, "mid1",    5,  2),
        (15, "mid2",    3,  9),
        (30, "late1",   7,  1),
        (30, "late2",   2,  6),
    ])
    config = SimConfig(n_floors=10, n_elevators=2, capacity=4)
    _run(requests, config, "Staggered Arrivals — no-peeking visible", "staggered")


# ------------------------------------------------------------------
# entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in SCENARIOS:
        print("Usage: python3 scenarios.py <name>")
        print(f"Available: {', '.join(SCENARIOS)}")
        sys.exit(1)
    SCENARIOS[sys.argv[1]]()
