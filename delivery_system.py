"""
FastBox Delivery System
-----------------------
Simulates a day of delivery operations for FastBox.
Reads input JSON, assigns packages to nearest agents,
runs the delivery simulation, and outputs a report.

Assumptions documented in README.md
"""

import json
import math
import random
import csv
import sys
import os
from collections import OrderedDict


def euclidean_distance(p1, p2):
    """Standard 2D Euclidean distance, rounded to 2 decimals."""
    return round(math.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2), 2)


def parse_input(filepath):
    """
    Parse the JSON input file. Handles two formats:
    - Dict style:  {"W1": [0, 0], ...}
    - List style:  [{"id": "W1", "location": [0, 0]}, ...]
    
    Also supports "warehouse" or "warehouse_id" in package entries.
    Returns (warehouses, agents, packages, new_agents) all normalized.
    """
    with open(filepath, 'r') as f:
        data = json.load(f)

    # normalize warehouses
    raw_wh = data.get("warehouses", {})
    if isinstance(raw_wh, list):
        warehouses = {w["id"]: w["location"] for w in raw_wh}
    else:
        warehouses = dict(raw_wh)

    # normalize agents
    raw_ag = data.get("agents", {})
    if isinstance(raw_ag, list):
        agents = {a["id"]: a["location"] for a in raw_ag}
    else:
        agents = dict(raw_ag)

    # normalize packages — handle both "warehouse" and "warehouse_id" keys
    packages = []
    for pkg in data.get("packages", []):
        wh_key = pkg.get("warehouse") or pkg.get("warehouse_id")
        packages.append({
            "id": pkg["id"],
            "warehouse": wh_key,
            "destination": pkg["destination"]
        })

    # bonus: mid-day agents (optional field)
    raw_new = data.get("new_agents", {})
    if isinstance(raw_new, list):
        new_agents = {a["id"]: a["location"] for a in raw_new}
    else:
        new_agents = dict(raw_new)

    return warehouses, agents, packages, new_agents


def assign_packages(warehouses, agents, packages, new_agents=None):
    """
    Assign each package to the nearest agent based on euclidean distance
    from the agent's initial position to the package's source warehouse.
    
    All assignments use initial positions — we don't update agent location
    during assignment phase. This keeps things deterministic and avoids
    order-dependent bias.
    
    Tie-breaking: lower agent ID wins (sorted alphabetically).
    
    If new_agents are provided (bonus feature), they get added to the pool
    after half the packages have been assigned.
    """
    assignments = {aid: [] for aid in agents}
    midpoint = len(packages) // 2

    for i, pkg in enumerate(packages):
        wh_loc = warehouses[pkg["warehouse"]]

        # bonus: inject new agents at the halfway mark
        if new_agents and i == midpoint:
            for nid, nloc in new_agents.items():
                if nid not in agents:
                    agents[nid] = nloc
                    assignments[nid] = []
                    print(f"  [MID-DAY] Agent {nid} joined at {nloc}")

        # find closest agent to this warehouse
        best_agent = None
        best_dist = float('inf')

        for aid in sorted(agents.keys()):  # sorted for tie-breaking
            d = euclidean_distance(agents[aid], wh_loc)
            if d < best_dist:
                best_dist = d
                best_agent = aid

        assignments[best_agent].append(pkg)

    return assignments


def simulate(warehouses, agents, assignments):
    """
    Run the actual delivery simulation.
    
    For each agent, go through assigned packages in order:
      1. Travel from current pos to warehouse (pickup)
      2. Travel from warehouse to destination (dropoff)
      3. Update current pos to destination
    
    Also tracks random delays (bonus) and route logs for visualization.
    """
    random.seed(42)  # fixed seed so results are reproducible
    results = {}

    for aid in sorted(assignments.keys()):
        pkgs = assignments[aid]
        pos = list(agents[aid])  # copy starting position
        total_dist = 0.0
        total_delay = 0
        route_log = [{"type": "start", "pos": list(pos), "label": aid}]

        for pkg in pkgs:
            wh_loc = warehouses[pkg["warehouse"]]
            dest = pkg["destination"]

            # leg 1: go to warehouse
            d1 = euclidean_distance(pos, wh_loc)
            total_dist += d1
            route_log.append({
                "type": "pickup", "from": list(pos), "to": list(wh_loc),
                "warehouse": pkg["warehouse"], "pkg": pkg["id"], "dist": d1
            })
            pos = list(wh_loc)

            # leg 2: warehouse to destination
            d2 = euclidean_distance(wh_loc, dest)
            total_dist += d2
            route_log.append({
                "type": "delivery", "from": list(wh_loc), "to": list(dest),
                "pkg": pkg["id"], "dist": d2
            })
            pos = list(dest)

            # bonus: random delay per delivery
            total_delay += random.randint(1, 30)

        total_dist = round(total_dist, 2)
        n = len(pkgs)
        efficiency = round(total_dist / n, 2) if n > 0 else 0

        results[aid] = {
            "packages_delivered": n,
            "total_distance": total_dist,
            "efficiency": efficiency,
            "route_log": route_log,
            "total_delay_minutes": total_delay
        }

    return results


def find_best_agent(results):
    """
    Best agent = lowest efficiency score (distance per package).
    Only considers agents who actually delivered something.
    Ties broken by agent ID alphabetically.
    """
    best = None
    best_eff = float('inf')

    for aid in sorted(results.keys()):
        r = results[aid]
        if r["packages_delivered"] == 0:
            continue
        if r["efficiency"] < best_eff:
            best_eff = r["efficiency"]
            best = aid

    # fallback if nobody delivered anything
    return best or sorted(results.keys())[0]


def build_report(results, best_agent):
    """Build the report dict in the format specified by the assignment."""
    report = OrderedDict()
    for aid in sorted(results.keys()):
        r = results[aid]
        report[aid] = {
            "packages_delivered": r["packages_delivered"],
            "total_distance": r["total_distance"],
            "efficiency": r["efficiency"]
        }
    report["best_agent"] = best_agent
    return report


def save_report(report, path="report.json"):
    """Write report to JSON file."""
    with open(path, 'w') as f:
        json.dump(report, f, indent=4)
    print(f"\n  [SAVED] Report -> {path}")


# --- Bonus: ASCII route visualization ---

def draw_ascii_map(warehouses, agents, results):
    """
    Render a simple ASCII grid showing warehouses, agents, destinations,
    and approximate delivery routes. Scales everything to fit in terminal.
    """
    # gather all coordinates to find bounds
    xs, ys = [], []
    for loc in warehouses.values():
        xs.append(loc[0]); ys.append(loc[1])
    for loc in agents.values():
        xs.append(loc[0]); ys.append(loc[1])
    for data in results.values():
        for step in data["route_log"]:
            if "to" in step:
                xs.append(step["to"][0]); ys.append(step["to"][1])

    if not xs:
        return

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    w = min(60, max_x - min_x + 3)
    h = min(30, max_y - min_y + 3)
    rx = max(max_x - min_x, 1)
    ry = max(max_y - min_y, 1)

    def scale(x, y):
        return int((x - min_x) / rx * (w - 1)), int((y - min_y) / ry * (h - 1))

    grid = [['.' for _ in range(w)] for _ in range(h)]

    # draw route paths
    for data in results.values():
        for step in data["route_log"]:
            if "from" in step and "to" in step:
                fx, fy = scale(*step["from"])
                tx, ty = scale(*step["to"])
                n = max(abs(tx - fx), abs(ty - fy), 1)
                for i in range(n + 1):
                    t = i / n
                    px, py = int(fx + t*(tx-fx)), int(fy + t*(ty-fy))
                    if 0 <= py < h and 0 <= px < w and grid[py][px] == '.':
                        grid[py][px] = '·'

    # overlay landmarks
    for wid, loc in warehouses.items():
        sx, sy = scale(*loc)
        if 0 <= sy < h and 0 <= sx < w: grid[sy][sx] = 'W'

    for aid, loc in agents.items():
        sx, sy = scale(*loc)
        if 0 <= sy < h and 0 <= sx < w: grid[sy][sx] = 'A'

    for data in results.values():
        for step in data["route_log"]:
            if step["type"] == "delivery":
                dx, dy = scale(*step["to"])
                if 0 <= dy < h and 0 <= dx < w: grid[dy][dx] = 'D'

    # print it out (flip Y so origin is at bottom-left)
    print("\n" + "=" * 62)
    print("  ROUTE MAP  |  W=Warehouse  A=Agent  D=Destination  ·=Route")
    print("=" * 62)
    for row in reversed(grid):
        print("  " + " ".join(row))
    print("=" * 62)


# --- Bonus: CSV export ---

def export_csv(results, best_agent, path="top_performer.csv"):
    """Export top performer stats to a CSV file."""
    r = results[best_agent]
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Agent ID", "Packages Delivered", "Total Distance",
                         "Efficiency", "Total Delay (min)"])
        writer.writerow([best_agent, r["packages_delivered"], r["total_distance"],
                         r["efficiency"], r["total_delay_minutes"]])
    print(f"  [SAVED] CSV  -> {path}")


# --- Pretty console output ---

def print_report(results, best_agent, assignments):
    """Print human-readable summary to console."""
    print("\n" + "=" * 62)
    print("  FASTBOX DELIVERY REPORT")
    print("=" * 62)

    total_pkgs = 0
    total_dist = 0.0

    for aid in sorted(results.keys()):
        r = results[aid]
        total_pkgs += r["packages_delivered"]
        total_dist += r["total_distance"]

        tag = " ★ BEST" if aid == best_agent else ""
        print(f"\n  Agent {aid}{tag}")
        print(f"  {'─' * 40}")
        print(f"    Delivered   : {r['packages_delivered']} packages")
        print(f"    Distance    : {r['total_distance']:.2f} units")
        print(f"    Efficiency  : {r['efficiency']:.2f} units/pkg")
        print(f"    Delay       : {r['total_delay_minutes']} min (simulated)")
        if assignments[aid]:
            ids = [p["id"] for p in assignments[aid]]
            print(f"    Packages    : {', '.join(ids)}")

    print(f"\n  {'═' * 40}")
    print(f"  Total packages : {total_pkgs}")
    print(f"  Total distance : {total_dist:.2f} units")
    print(f"  Best agent     : {best_agent}")
    print("=" * 62)


# --- Main ---

def main():
    """
    Entry point. Accepts an optional JSON file path as argument,
    otherwise defaults to data.json in the script's directory.
    """
    # figure out which file to use
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        input_file = os.path.join(script_dir, "data.json")

    print("=" * 62)
    print("  FASTBOX DELIVERY SYSTEM")
    print("=" * 62)
    print(f"\n  Input: {input_file}")

    # step 1: load data
    try:
        warehouses, agents, packages, new_agents = parse_input(input_file)
    except FileNotFoundError:
        print(f"\n  ERROR: File not found — {input_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"\n  ERROR: Bad JSON — {e}")
        sys.exit(1)

    print(f"  Warehouses : {len(warehouses)} ({', '.join(sorted(warehouses))})")
    print(f"  Agents     : {len(agents)} ({', '.join(sorted(agents))})")
    print(f"  Packages   : {len(packages)}")
    if new_agents:
        print(f"  New agents : {len(new_agents)} (joining mid-day)")

    # step 2: assign packages to agents
    print("\n  Assigning packages to nearest agents...")
    assignments = assign_packages(warehouses, agents, packages, new_agents)
    for aid in sorted(assignments):
        ids = [p["id"] for p in assignments[aid]]
        print(f"    {aid} <- {', '.join(ids) if ids else '(none)'}")

    # step 3: simulate deliveries
    print("\n  Running simulation...")
    results = simulate(warehouses, agents, assignments)

    # step 4: find best agent and generate report
    best = find_best_agent(results)
    report = build_report(results, best)

    # output paths — save next to the input file
    out_dir = os.path.dirname(os.path.abspath(input_file))
    report_path = os.path.join(out_dir, "report.json")
    csv_path = os.path.join(out_dir, "top_performer.csv")

    save_report(report, report_path)
    print_report(results, best, assignments)
    draw_ascii_map(warehouses, agents, results)
    export_csv(results, best, csv_path)

    # sanity check: make sure nothing got lost
    delivered = sum(r["packages_delivered"] for r in results.values())
    if delivered == len(packages):
        print(f"\n  ✓ All {delivered} packages delivered successfully.")
    else:
        print(f"\n  ✗ WARNING: {delivered}/{len(packages)} packages delivered!")

    print()


if __name__ == "__main__":
    main()
