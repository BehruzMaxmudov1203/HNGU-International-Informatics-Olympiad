"""Annex 7: count the stable intervals of a solar + battery + grid microgrid.

Input folder (default ``Annex7-20260415/`` next to this script) with
``solar.csv`` (interval, output), ``grid.csv`` (interval, limit, co2_factor),
``battery.csv`` (capacity, max_charge, max_discharge, initial_charge,
min_safe_level) and ``buildings.csv`` (id, type, interval, base, flex,
priority).

For each of the 96 intervals the load (base load plus flexible load) is
covered in the order solar -> battery -> grid. If that is not enough, the
flexible load of building types L and C is curtailed, lowest priority value
first. An interval is stable when the load is covered, the battery stays at or
above its safe level, and the grid CO2 penalty does not exceed the limit.

All numbers are parsed from their decimal text into ``fractions.Fraction`` so
that energy balances are exact; with floats, a load that is covered exactly
could leave a residue such as 2e-14 and be reported as unmet, and the result
depended on the summation order (Python 3.12 changed ``sum()`` for floats).

The script prints the number of stable intervals.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "Annex7-20260415"
N_INTERVALS = 96
PENALTY_LIMIT = 30
PENALTY_GRID_SHARE = Fraction(4, 5)  # penalty applies above 80% of the grid limit
CURTAILABLE_TYPES = ("L", "C")
MANDATORY_FLEX_TYPES = ("M", "D")


@dataclass
class Battery:
    capacity: Fraction
    max_charge: Fraction
    max_discharge: Fraction
    level: Fraction
    min_safe: Fraction

    def available_discharge(self, needed: Fraction) -> Fraction:
        """Energy the battery can supply now without going below the safe level."""
        headroom = self.level - self.min_safe if self.level > self.min_safe else Fraction(0)
        return max(min(needed, self.max_discharge, headroom), Fraction(0))

    def update(self, excess_solar: Fraction, discharged: Fraction) -> None:
        """Charge from excess solar, subtract the discharged energy, cap at capacity."""
        self.level += min(excess_solar, self.max_charge, self.capacity - self.level)
        self.level -= discharged
        self.level = min(self.level, self.capacity)


@dataclass(frozen=True)
class Building:
    id: str
    type: str
    base: Fraction
    flex: Fraction
    priority: int


@dataclass
class Inputs:
    solar: list[Fraction]
    grid_limit: list[Fraction]
    co2_factor: list[Fraction]
    battery: Battery
    loads: dict[int, list[Building]] = field(default_factory=dict)


def _data_rows(path: Path) -> list[list[str]]:
    """Return the non-empty data rows of a CSV file (header skipped)."""
    if not path.exists():
        raise FileNotFoundError(f"input file not found: {path}")
    with path.open(encoding="utf-8", newline="") as f:
        rows = [row for row in csv.reader(f) if row]
    return rows[1:]


def _interval(text: str) -> int:
    value = int(text)
    if not 0 <= value <= N_INTERVALS:
        raise ValueError(f"interval {value} outside 0..{N_INTERVALS}")
    return value


def load_inputs(data_dir: Path) -> Inputs:
    solar = [Fraction(0)] * (N_INTERVALS + 1)
    for idx, value in _data_rows(data_dir / "solar.csv"):
        solar[_interval(idx)] = Fraction(value)

    grid_limit = [Fraction(0)] * (N_INTERVALS + 1)
    co2_factor = [Fraction(0)] * (N_INTERVALS + 1)
    for idx, limit, co2 in _data_rows(data_dir / "grid.csv"):
        grid_limit[_interval(idx)] = Fraction(limit)
        co2_factor[_interval(idx)] = Fraction(co2)

    battery_path = data_dir / "battery.csv"
    if not battery_path.exists():
        raise FileNotFoundError(f"input file not found: {battery_path}")
    with battery_path.open(encoding="utf-8", newline="") as f:
        row = next(csv.DictReader(f), None)
    if row is None:
        raise ValueError(f"{battery_path} has no data row")
    battery = Battery(
        capacity=Fraction(row["capacity"]),
        max_charge=Fraction(row["max_charge"]),
        max_discharge=Fraction(row["max_discharge"]),
        level=Fraction(row["initial_charge"]),
        min_safe=Fraction(row["min_safe_level"]),
    )

    loads: dict[int, list[Building]] = defaultdict(list)
    for b_id, b_type, interval, base, flex, priority in _data_rows(data_dir / "buildings.csv"):
        loads[int(interval)].append(
            Building(b_id, b_type, Fraction(base), Fraction(flex), int(priority))
        )
    return Inputs(solar, grid_limit, co2_factor, battery, dict(loads))


def is_stable_interval(
    t: int, inputs: Inputs, battery: Battery, discharge_on_failure: bool = False
) -> bool:
    """Simulate interval ``t``, update ``battery`` in place and return stability.

    By default the battery keeps the energy it would have supplied in an
    interval whose load stays unmet, as in the submitted solution.
    ``discharge_on_failure=True`` subtracts that energy instead. Which rule the
    task intended is not known (see the README, "Known limitations").
    """
    buildings = inputs.loads.get(t, [])
    base_total = sum(b.base for b in buildings)
    curtailable = sorted(
        (b.priority, b.flex) for b in buildings if b.type in CURTAILABLE_TYPES and b.flex > 0
    )
    mandatory_flex = sum(b.flex for b in buildings if b.type in MANDATORY_FLEX_TYPES)
    total_load = base_total + (sum(f for _, f in curtailable) + mandatory_flex)

    solar_used = min(inputs.solar[t], total_load)
    remaining = total_load - solar_used
    battery_used = battery.available_discharge(remaining)
    remaining -= battery_used
    grid_used = min(remaining, inputs.grid_limit[t])
    remaining -= grid_used

    # Curtail flexible L/C load, lowest priority value first.
    for _, flex in curtailable:
        if remaining <= 0:
            break
        remaining -= min(remaining, flex)

    excess_solar = inputs.solar[t] - solar_used
    if remaining > 0:  # load not covered
        battery.update(excess_solar, battery_used if discharge_on_failure else Fraction(0))
        return False

    battery.update(excess_solar, battery_used)
    if battery.level < battery.min_safe:
        return False
    penalty = 0
    if grid_used > PENALTY_GRID_SHARE * inputs.grid_limit[t]:
        penalty = math.ceil((grid_used * inputs.co2_factor[t]) / 3)
    return penalty <= PENALTY_LIMIT


def count_stable_intervals(inputs: Inputs, discharge_on_failure: bool = False) -> int:
    battery = Battery(**vars(inputs.battery))  # do not mutate the loaded state
    return sum(
        is_stable_interval(t, inputs, battery, discharge_on_failure)
        for t in range(1, N_INTERVALS + 1)
    )


def solve(data_dir: Path, discharge_on_failure: bool = False) -> int:
    return count_stable_intervals(load_inputs(data_dir), discharge_on_failure)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Annex 7 energy solver")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--discharge-in-unstable-intervals",
        action="store_true",
        help="alternative rule: also subtract the battery energy drawn in intervals "
        "whose load stays unmet (the default keeps it, as in the submitted solution)",
    )
    args = parser.parse_args(argv)
    try:
        print(solve(args.data_dir, discharge_on_failure=args.discharge_in_unstable_intervals))
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
