#!/usr/bin/env bash
# Runs each demo scenario in order. Press Enter between scenarios.
# Outputs (positions + summary per scenario) go to demo/out/.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
mkdir -p demo/out

run() {
  local name=$1 desc=$2; shift 2
  echo
  echo "=================================================================="
  echo " $name: $desc"
  echo " args: $*"
  echo "=================================================================="
  echo "--- input ---"; cat "demo/$name.csv"; echo
  "$PY" -m elevator.cli "demo/$name.csv" "$@" \
    --positions-out "demo/out/${name}_positions.csv" \
    --summary-out   "demo/out/${name}_summary.txt"
  echo "--- positions (first 25 ticks) ---"
  head -26 "demo/out/${name}_positions.csv" | tail -25 | tr '\n' ' '; echo
  read -rp $'\n[Enter for next scenario] '
}

run 1_sample   "Brief's sample: p1/p2 share E1, E2 takes p3" --floors 100 --elevators 2 --capacity 8
run 2_capacity "Capacity: 4 riders, capacity 2 -> second trip"  --floors 10 --elevators 1 --capacity 2
run 3_invalid  "Invalid rows skipped, valid one still served"   --floors 10 --elevators 1
run 4_balance  "Cost function: cheapest car (tie -> lower id)"  --floors 10 --elevators 2
run 5_look     "LOOK sweep: pick up on the way, then reverse"   --floors 10 --elevators 1
run 6_idle     "Idle car parks; late request served on arrival" --floors 10 --elevators 1

echo; echo "=== Automated tests ==="
"$PY" -m pytest tests/ -v
