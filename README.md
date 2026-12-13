# Elevator System Simulation

A Python discrete-time simulation of a destination-dispatch elevator system.

> **Design-first approach:** the full architecture, data-structure choices, and algorithm rationale were written in [`DESIGN.md`](DESIGN.md) before any code was written.

## How to run

```bash
# Install (no external deps — stdlib only)
python -m pip install -e .   # optional, makes `elevator` importable anywhere

# Run with the sample requests
python -m elevator.cli requests.csv --floors 100 --elevators 2 --capacity 8

# All options
python -m elevator.cli <requests.csv> \
  --floors 100          # number of floors (default 100)
  --elevators 2         # number of elevators (default 2)
  --capacity 8          # max passengers per car (default 8)
  --start-floor 1       # floor all cars start on (default 1)
  --positions-out positions.csv
  --summary-out   summary.txt
```

### Input format

```csv
time,id,source,dest
0,passenger1,1,51
0,passenger2,1,37
10,passenger3,20,1
```

### Output

- **`positions.csv`** — one row per tick: `time,E1,E2,...`
- **`summary.txt`** — wait / travel / total statistics plus per-elevator counters; also printed to stdout

## Run tests

```bash
python -m pytest tests/ -v
```

## Time spent

~3 hours: design review, core simulation loop, scheduler, logger, tests.

## Assumptions and simplifications

- All elevators start idle at floor 1 (configurable via `--start-floor`).
- Boarding and alighting take zero time.
- Assignment is permanent: a passenger's elevator never changes after assignment.
- Invalid rows (`source == dest`, floors out of range) are skipped and reported to stderr.
- One time unit = one floor of travel; no acceleration model.

## Trade-offs

| Choice | Rationale |
|---|---|
| LOOK algorithm | Simple sweep with bounded wait; easy to reason about correctness |
| Cost = wait + travel | Directly minimises the stated objective; no tuning required |
| stdlib only | No install step; nothing to break |
| Streaming CSV writer | Memory stays flat regardless of simulation length |

## What I'd improve with more time

- **Visualisation** — ASCII or matplotlib floor chart ticking in real time.
- **Alternative schedulers** — round-robin and nearest-car to benchmark against LOOK.
- **Predictive parking** — idle elevators move to where recent demand was highest.
- **Express elevator support** — cars restricted to a subset of floors.
- **Async / real-time mode** — requests arrive via stdin rather than a pre-loaded CSV.
