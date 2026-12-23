"""Annex 6: count the destinations that can be served under a CO2 limit.

Input folder (default ``Annex6-20260415/`` next to this script) with
``nodes.csv``, ``roads.csv``, ``vehicles.csv`` and ``demand.csv``.

Model implemented (as in the original solution):

* Shortest paths from the warehouse use only unblocked roads and are ranked by
  distance first, then by accumulated CO2 (``distance * co2_factor``).
* All numbers are parsed from their decimal text into ``fractions.Fraction``,
  so sums and limit checks are exact (no floating-point rounding at limits).
* A vehicle can serve a demand if it has cooling when medicine is requested,
  reaches the node before the medicine expires (one-way time), fits all
  round trips into the node's opening hours, and stays within its fuel limit.
* For each demand the feasible vehicle with the lowest total CO2 (then the
  shortest total distance) is chosen.
* Destinations are then served greedily in the order hospital (H), school (S),
  residential (R); higher priority first; then lower CO2 and distance, while
  the cumulative CO2 stays within the limit.

The script prints the number of destinations served.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import math
import sys
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "Annex6-20260415"
DEFAULT_CO2_LIMIT = Fraction(800)

# Service order of destination types: lower rank is served first.
TYPE_RANK = {"H": 0, "S": 1, "R": 2}
UNKNOWN_TYPE_RANK = 99


@dataclass(frozen=True)
class Node:
    id: str
    type: str
    open: Fraction
    close: Fraction


@dataclass(frozen=True)
class Vehicle:
    id: str
    capacity: Fraction
    fuel_limit: Fraction
    speed: Fraction
    cooling: int


@dataclass(frozen=True)
class Demand:
    node: str
    water: Fraction
    food: Fraction
    med: Fraction
    priority: int
    expiry_hours: Fraction

    @property
    def total(self) -> Fraction:
        return self.water + self.food + self.med


@dataclass(frozen=True)
class Assignment:
    node: str
    type: str
    vehicle: str
    trips: int
    priority: int
    total_distance: Fraction
    total_co2: Fraction

    @property
    def service_key(self) -> tuple[int, int, Fraction, Fraction]:
        """Sort key for greedy service: type rank, priority (desc), CO2, distance."""
        rank = TYPE_RANK.get(self.type, UNKNOWN_TYPE_RANK)
        return (rank, -self.priority, self.total_co2, self.total_distance)


Graph = dict[str, list[tuple[str, Fraction, Fraction]]]


@dataclass(frozen=True)
class Problem:
    nodes: dict[str, Node]
    graph: Graph
    vehicles: list[Vehicle]
    demands: list[Demand]

    @property
    def warehouse(self) -> str:
        for node in self.nodes.values():
            if node.type == "W":
                return node.id
        raise ValueError("no warehouse node (type 'W') in nodes.csv")


def _read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"input file not found: {path}")
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_problem(data_dir: Path) -> Problem:
    """Read the four CSV files of the task."""
    nodes = {
        row["id"]: Node(row["id"], row["type"], Fraction(row["open"]), Fraction(row["close"]))
        for row in _read_rows(data_dir / "nodes.csv")
    }
    graph: Graph = defaultdict(list)
    for row in _read_rows(data_dir / "roads.csv"):
        if row["blocked"] != "0":
            continue
        a, b = row["from"], row["to"]
        distance, factor = Fraction(row["distance"]), Fraction(row["co2_factor"])
        graph[a].append((b, distance, factor))
        graph[b].append((a, distance, factor))
    vehicles = [
        Vehicle(
            row["id"],
            Fraction(row["capacity"]),
            Fraction(row["fuel_limit"]),
            Fraction(row["speed"]),
            int(row["cooling"]),
        )
        for row in _read_rows(data_dir / "vehicles.csv")
    ]
    demands = [
        Demand(
            row["node"],
            Fraction(row["water"]),
            Fraction(row["food"]),
            Fraction(row["med"]),
            int(row["priority"]),
            Fraction(row["expiry_hours"]),
        )
        for row in _read_rows(data_dir / "demand.csv")
    ]
    return Problem(nodes, dict(graph), vehicles, demands)


def shortest_paths(graph: Graph, source: str) -> dict[str, tuple[Fraction, Fraction]]:
    """Single-source Dijkstra on (distance, co2) compared lexicographically.

    Returns ``{node: (distance, co2)}`` for every node reachable from ``source``.
    Stale heap entries are skipped instead of being expanded again.
    """
    zero = Fraction(0)
    best: dict[str, tuple[Fraction, Fraction]] = {source: (zero, zero)}
    heap: list[tuple[Fraction, Fraction, str]] = [(zero, zero, source)]
    while heap:
        dist, co2, u = heapq.heappop(heap)
        if (dist, co2) > best[u]:
            continue  # stale entry
        for v, d, factor in graph.get(u, ()):
            candidate = (dist + d, co2 + d * factor)
            if v not in best or candidate < best[v]:
                best[v] = candidate
                heapq.heappush(heap, (*candidate, v))
    return best


def evaluate(
    demand: Demand,
    vehicle: Vehicle,
    node: Node,
    path_cost: tuple[Fraction, Fraction],
) -> Assignment | None:
    """Return the assignment of ``vehicle`` to ``demand`` or ``None`` if infeasible.

    ``path_cost`` is the (distance, co2) of the shortest path to ``node``.
    """
    trips = math.ceil(demand.total / vehicle.capacity)
    if demand.med > 0 and vehicle.cooling != 1:
        return None
    dist, co2 = path_cost
    one_way_time = dist / vehicle.speed
    if demand.med > 0 and one_way_time > demand.expiry_hours:
        return None
    first_arrival = max(node.open, 0)
    last_arrival = first_arrival + (trips - 1) * (2 * one_way_time)
    if last_arrival > node.close:
        return None
    total_distance = 2 * dist * trips
    if total_distance > vehicle.fuel_limit:
        return None
    return Assignment(
        node=node.id,
        type=node.type,
        vehicle=vehicle.id,
        trips=trips,
        priority=demand.priority,
        total_distance=total_distance,
        total_co2=2 * co2 * trips,
    )


def best_assignments(problem: Problem) -> list[Assignment]:
    """Pick, for each demand, the feasible vehicle with the lowest (CO2, distance)."""
    costs = shortest_paths(problem.graph, problem.warehouse)  # computed once
    chosen = []
    for demand in problem.demands:
        cost = costs.get(demand.node)
        if cost is None:
            continue  # unreachable from the warehouse
        node = problem.nodes.get(demand.node)
        if node is None:
            raise ValueError(f"demand node {demand.node!r} is missing from nodes.csv")
        options = [
            a for vehicle in problem.vehicles if (a := evaluate(demand, vehicle, node, cost))
        ]
        if options:
            # min() keeps the first vehicle (file order) among equal keys.
            chosen.append(min(options, key=lambda a: (a.total_co2, a.total_distance)))
    return chosen


def greedy_service(assignments: Iterable[Assignment], co2_limit: Fraction) -> list[Assignment]:
    """Serve destinations in priority order while the total CO2 stays within the limit."""
    served, total = [], Fraction(0)
    for assignment in sorted(assignments, key=lambda a: a.service_key):
        if total + assignment.total_co2 <= co2_limit:
            served.append(assignment)
            total += assignment.total_co2
    return served


def solve(data_dir: Path, co2_limit: Fraction = DEFAULT_CO2_LIMIT) -> int:
    """Return the number of destinations served."""
    problem = load_problem(data_dir)
    return len(greedy_service(best_assignments(problem), co2_limit))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Annex 6 logistics solver")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--co2-limit", type=Fraction, default=DEFAULT_CO2_LIMIT)
    args = parser.parse_args(argv)
    try:
        print(solve(args.data_dir, args.co2_limit))
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
