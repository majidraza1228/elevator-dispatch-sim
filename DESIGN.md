# Elevator System Simulation: Design

> **Written upfront, before any code.** This document captures the approach, architecture and data structure choices made during the design phase. It is the starting point for the demo walkthrough.

A Python, discrete-time simulation of a **destination dispatch** elevator system. Passengers give their origin and destination when they request. The system assigns each one to an elevator immediately, and every elevator moves one floor per time step.

---

## 1. Objectives and how this design meets them

| # | Objective (from the brief) | How the design meets it |
|---|---|---|
| 1 | **Serve all requests eventually.** No passenger waits forever. | Elevators sweep in one direction until no work remains ahead, then reverse (LOOK), so every waiting passenger is reached within a bounded time. The simulation only ends when every passenger is delivered. |
| 2 | **Minimize total time per passenger** (`total_time = wait_time + travel_time`) | Each new passenger goes to the elevator with the lowest estimated wait plus travel time. |
| 3 | **Honor elevator constraints** (capacity) | A car never carries more than `capacity` riders. In destination dispatch, assignment is permanent so a rider boards any time their assigned car arrives — direction is handled by the cost function at assignment time, not at boarding. |

---

## 2. Rules the simulation follows

**System type: destination dispatch**
- Each request includes both the origin and the destination floor.
- The system assigns the passenger to one elevator **at the moment of the request**.
- The assignment and the destination never change afterwards.

**Time modeling**
- Time is an integer counter `t = 0, 1, 2, ...`, not real clock time.
- One time unit equals one floor of travel, up or down.
- The simulation ticks **one unit at a time**, even when the next request is far ahead.
- **No peeking:** at tick `t`, only requests with `time <= t` are visible.

---

## 3. Requirements

| Requirement | How it's handled |
|---|---|
| Configurable number of elevators (e.g. 1–10) | `--elevators` / `SimConfig.n_elevators` |
| Configurable number of floors `n` | `--floors` / `SimConfig.n_floors` |
| Configurable max passengers per elevator | `--capacity` / `SimConfig.capacity` |
| A scheduler algorithm of your choice | Cost-based destination dispatch (section 6) |
| A function that accepts the list of requests | `run_simulation(requests, config) -> Result` |
| Elevator positions log | `positions.csv`: one row per tick from `t = 0` |
| Passenger summary statistics | `summary.txt`: min / max / average wait and total time, plus observations |

### Input

A CSV with header `time,id,source,dest`:

```csv
time,id,source,dest
0,passenger1,1,51
0,passenger2,1,37
10,passenger3,20,1
```

- `time`: integer time step when the request is made
- `id`: unique passenger ID
- `source`: origin floor
- `dest`: destination floor

### Output

**1. Elevator positions log** (`positions.csv`): one row per time step, starting from 0.

```csv
time,E1,E2
0,1,1
1,2,1
...
```

**2. Passenger summary statistics** (printed and saved to `summary.txt`):
- Minimum, maximum and average **wait time**
- Minimum, maximum and average **total time**
- Other observations: median and p95, travel time, trips per elevator, idle time, and how often a car arrived full

---

## 4. Architecture

```
requests.csv -> RequestFeed (time <= t only) -> Simulation (tick loop) -> Scheduler.assign()
                                                     |
                                                     +-> PositionLogger -> positions.csv
                                                     +-> Stats          -> summary.txt
```

### Tick loop (same order every tick)

1. **Release** the requests with `time == t`.
2. **Assign** each new passenger to an elevator. This is permanent.
3. **Unload** riders whose destination is the current floor.
4. **Load** assigned riders waiting at this floor, up to capacity. Direction is not checked at boarding — the assignment already committed the car to this passenger.
5. **Log** every elevator's floor for tick `t`.
6. **Move** each elevator one floor, or keep it idle.
7. **Stop** when every request has been released and delivered.

### Main classes

| Class | Responsibility |
|---|---|
| `SimConfig` | Number of floors, elevators and capacity, plus the starting floor |
| `Request` / `Passenger` | Request data and timings (`request_tick`, `pickup_tick`, `dropoff_tick`) |
| `Elevator` | Floor, direction (UP / DOWN / IDLE), riders, stops, boarding and moving |
| `RequestFeed` | Releases only requests with `time <= t` (enforces no peeking) |
| `Scheduler` | `assign(passenger, elevators, t) -> elevator_id` |
| `Simulation` | Runs the tick loop |
| `PositionLogger`, `Stats` | Write the two outputs |

### Data structures: choices, pros and cons

Everything comes from the Python standard library (`dict`, `list`, `collections.deque`, `heapq`, `bisect`, `dataclass`, `Enum`).
Notation: k = number of elevators, s = stops on one elevator, m = number of passengers.

| Purpose (objective) | Chosen structure | Pros | Cons | Alternative considered |
|---|---|---|---|---|
| **Store requests, no peeking** | List sorted by `time` + an index cursor that only moves forward | Simple; releasing each request is O(1); can never read the future | Needs one sort up front (O(m log m)) | `heapq` priority queue: handles requests arriving out of order, but each pop is O(log m) and it isn't needed for a fixed CSV |
| **Find a passenger, assign once** | `dict[id, Passenger]`; `assigned_car` is set once and setting it again raises an error | O(1) lookup; catches duplicate IDs; enforces "assignment can't change" in code | Uses memory for every passenger (fine at this scale) | Plain list: O(m) search and no duplicate check |
| **Riders waiting for a car (serve everyone)** | For each car, `dict[floor, deque[Passenger]]` | O(1) add and remove; first in, first out, so the longest-waiting rider boards first when space is tight | Slightly more code than a single list | One list per car: removing from the front is O(n), and fair ordering is harder |
| **Starvation guarantee** | LOOK sweep bounded at `2×(n−1)` ticks; FIFO deque per floor ensures fairness within a car | Every assigned passenger is reached within one full sweep; no extra heap needed | LOOK bound is a worst-case guarantee, not per-passenger tracking | Min-heap of `(request_tick, id)`: O(1) "longest wait" query but adds complexity; not needed when LOOK already bounds the wait |
| **Direction logic (LOOK)** | Sorted list of stop floors per car, kept with `bisect` | "Any stop above me?" is one O(log s) lookup; the next stop is easy to find | Inserting a stop is O(s) | `set` of floors: O(1) insert, but finding the next stop means scanning all stops. Two heaps (up and down): fast, but harder to explain and to keep in sync |
| **Riders on board (capacity)** | `dict[dest_floor, list[Passenger]]` + an integer `load` counter | Unloading at a floor is one dict pop; checking capacity is O(1) | Two values (dict and counter) must be kept in step | Flat list of riders: unloading means scanning every rider |
| **Elevator state** | `@dataclass Elevator` with `floor: int` and `direction: Enum(UP, DOWN, IDLE)` | Readable and type-checked; an enum rules out invalid directions | None worth noting | Plain dict or tuple: shorter, but error-prone and harder to read |
| **Settings** | Frozen `@dataclass SimConfig` | Validated once and can't be changed partway through a run | Needs a new object for each setting change (good for tests anyway) | Global variables: easy to change by mistake |
| **Positions log** | Stream rows to CSV with `csv.writer` as each tick runs | Memory stays flat on long runs; the file is ready even if the run stops | Harder to re-analyze in memory (just reread the CSV) | Keep every row in a list and write at the end: simpler, but memory grows with time |
| **Stats** | Per-passenger timestamps collected into lists, plus simple counters per car | min / max / avg / p95 all come from the same lists; counters cost nothing per tick | Percentiles need a sort at the end (O(m log m), once) | Running min/max/sum: O(1) memory, but no median or p95 |

**Why this mix:** every operation the simulation does each tick is O(1) or O(log s). The structures are all standard and easy to explain in an interview, and each one maps directly to an objective in the brief.

---

## 5. Assumptions

- Floors are numbered `1..n`. Invalid rows (a floor out of range, or `source == dest`) are skipped and reported.
- All elevators start idle at floor 1.
- Boarding and leaving take no extra time.
- `wait = pickup_tick - request_tick`, `travel = dropoff_tick - pickup_tick`, `total = wait + travel`.
- A passenger can board on the same tick as their request if their elevator is already at that floor.
- The positions log shows each floor at the start of the tick.

---

## 6. Scheduler algorithm

**Assignment:** for each new passenger, score every elevator and pick the lowest. Ties go to the lowest elevator ID.

```
cost = estimated wait + estimated travel + capacity penalty
```

- **Estimated wait:** floors to reach the passenger along the elevator's current sweep.
- **Estimated travel:** `|dest - source|` plus any extra stops on the way.
- **Capacity penalty:** a large cost if the car would be over capacity.

**Movement (LOOK):** an elevator keeps its direction while it has stops ahead. Otherwise it reverses, or goes idle if it has no work.

**Why nobody waits forever:** an elevator with work sweeps the whole building within `2 x (n - 1)` ticks. If a car arrives full, the rider stays assigned and boards on the next pass.

### Worked example (PDF sample, 2 elevators)

| Passenger | Trip | Elevator | Wait | Total |
|---|---|---|---|---|
| passenger1 | 1 → 51 at t=0 | E1 | 0 | 50 |
| passenger2 | 1 → 37 at t=0 | E1 | 0 | 36 |
| passenger3 | 20 → 1 at t=10 | E2 | 19 | 38 |

At t=10, E1 is at floor 11 heading up, so it would need about 71 ticks to reach floor 20. Idle E2 needs 19, so passenger3 goes to E2.
**Summary:** wait min 0, max 19, avg 6.3; total min 36, max 50, avg 41.3.

---

## 7. Testing

- **Unit tests:** input validation, movement of one floor per tick, the capacity limit, stats.
- **Hand-checked cases:** the PDF sample matches the numbers above.
- **Invariants:** every passenger is delivered; `total = wait + travel`; one log row per tick; no peeking (a run cut off at time T matches the full run up to T).
- **Stress test:** 10 elevators, 100 floors, 500 requests; all are served.

---

## 8. Bonus (optional)

These go beyond the required scope and are only added if time allows.

- **Other algorithms:** round robin, nearest car and zone-based schedulers, compared against the default on the same input.
- **Express elevators:** a car with a set of allowed floors, for example the lobby and every 10th floor. The scheduler only assigns riders whose origin and destination are both on that list.
- **Fairness vs efficiency:** compare average against p95 and max wait while adjusting the "delay to other riders" weight.
- **Other control models** (for comparison only):
  - *Up/down buttons:* the destination is hidden until the passenger boards.
  - *One trip at a time:* no shared pickups.
- **Predictive parking:** idle elevators wait where recent requests started. It's behind a flag and off by default.

---

## 9. Deliverables

- [ ] Public GitHub repository with the Python code
- [ ] `README.md` that covers:
  - [ ] How to run the code
  - [ ] How long you spent on the project
  - [ ] Assumptions, simplifications and trade-offs
  - [ ] What you'd improve with more time
- [ ] Be ready to present the simulation and explain the decisions. Visualizations and stats are optional.
