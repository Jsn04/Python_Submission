# FastBox Delivery System 🚚

A logistics simulator that models one day of delivery operations for FastBox. It reads input data (warehouses, agents, packages) from JSON, figures out the best agent for each package, simulates the deliveries, and spits out a report.

## How to Run

You need **Python 3.6+** — no pip installs, everything uses the standard library.

```bash
# run with default data.json
python3 delivery_system.py

# run with a specific file
python3 delivery_system.py path/to/input.json

# run a test case
python3 delivery_system.py "Python Assignment -2026/Python Assignment(Delivery System Test Cases)/test_case_1.json"
```

It generates two output files next to the input:
- `report.json` — the main delivery report
- `top_performer.csv` — CSV with the best agent's stats

## What It Does

1. **Parses JSON** — supports both dict format (`"W1": [0, 0]`) and list format (`[{"id": "W1", "location": [0, 0]}]`)
2. **Assigns packages** — each package goes to whichever agent is closest to the package's warehouse (Euclidean distance)
3. **Simulates delivery** — agent travels to warehouse (pickup), then to destination (dropoff), tracking total distance
4. **Generates report** — packages delivered, total distance, efficiency (distance/packages), and best agent
5. **Bonus stuff** — random delays, ASCII map, mid-day agent joining, CSV export

## Input Format

```json
{
  "warehouses": {
    "W1": [0, 0],
    "W2": [50, 75]
  },
  "agents": {
    "A1": [5, 5],
    "A2": [60, 60]
  },
  "packages": [
    {"id": "P1", "warehouse": "W1", "destination": [30, 40]},
    {"id": "P2", "warehouse": "W2", "destination": [70, 90]}
  ]
}
```

For the mid-day joining bonus, add `"new_agents": {"A4": [50, 50]}` to the JSON.

## Output

```json
{
    "A1": {"packages_delivered": 2, "total_distance": 121.21, "efficiency": 60.6},
    "A2": {"packages_delivered": 2, "total_distance": 79.21, "efficiency": 39.6},
    "A3": {"packages_delivered": 1, "total_distance": 14.14, "efficiency": 14.14},
    "best_agent": "A3"
}
```

## Assumptions

These are the judgment calls I made where the spec was ambiguous:

1. **Assignments use starting positions** — all package assignments are based on where agents start, not where they end up after previous assignments. This keeps it deterministic and avoids order-dependent quirks.

2. **Delivery order = input order** — each agent delivers their packages in whatever order they appear in the JSON. No fancy optimization here since the spec didn't mention it.

3. **Route is: current pos → warehouse → destination** — for each package, agent first goes to pick it up, then drops it off. After delivery, agent's position updates to the destination.

4. **Efficiency = total_distance / packages_delivered** — lower is better. An agent delivering 2 packages over 80 units (40 per package) beats one delivering 1 package over 50 units.

5. **Idle agents get efficiency = 0** — if an agent delivered nothing, efficiency is 0 rather than undefined. They're excluded from best-agent consideration.

6. **Tie-breaking by ID** — if two agents are the same distance from a warehouse, the one with the alphabetically lower ID gets the package (A1 beats A2). Makes results reproducible.

## Bonus Features

- **Random delays**: each delivery gets a 1-30 minute simulated delay (seeded with 42 for reproducibility)
- **ASCII map**: prints a grid showing warehouses (W), agents (A), destinations (D), and routes (·)
- **Mid-day agent joining**: if `"new_agents"` is in the JSON, they join after half the packages are assigned
- **CSV export**: best agent's stats go to `top_performer.csv`

## Project Structure

```
├── delivery_system.py          # all the logic
├── data.json                   # default input (base case)
├── report.json                 # generated report
├── top_performer.csv           # generated CSV
├── README.md                   # you're reading it
└── Python Assignment -2026/    # original assignment files + test cases
```

## Test Results

Ran against all 10 provided test cases — all pass (every package gets delivered):

| Test | Warehouses | Agents | Packages | Status |
|------|-----------|--------|----------|--------|
| 1 | 5 | 4 | 12 | ✓ |
| 2 | 3 | 3 | 10 | ✓ |
| 3 | 4 | 4 | 6 | ✓ |
| 4 | 5 | 5 | 12 | ✓ |
| 5 | 5 | 5 | 10 | ✓ |
| 6 | 4 | 4 | 9 | ✓ |
| 7 | 4 | 4 | 10 | ✓ |
| 8 | 5 | 4 | 11 | ✓ |
| 9 | 3 | 4 | 8 | ✓ |
| 10 | 5 | 4 | 11 | ✓ |
