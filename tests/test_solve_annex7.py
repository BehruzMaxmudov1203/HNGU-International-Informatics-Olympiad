import csv
from fractions import Fraction

import pytest

import solve_Annex7 as annex7


def test_fixture_counts(fixtures_dir):
    data = fixtures_dir / "annex7"
    # Interval 2 is unmet. The default (submitted) rule keeps the battery energy of
    # that interval; with the alternative rule interval 4 also becomes unmet.
    assert annex7.solve(data) == 94
    assert annex7.solve(data, discharge_on_failure=True) == 93


def test_battery_trace(fixtures_dir):
    inputs = annex7.load_inputs(fixtures_dir / "annex7")
    battery = annex7.Battery(**vars(inputs.battery))
    stable = [
        annex7.is_stable_interval(t, inputs, battery, discharge_on_failure=True) for t in (1, 2)
    ]
    assert stable == [True, False]
    assert battery.level == 40  # 50 + 20 charged in t=1, 30 discharged in t=2


def test_penalty_boundary(fixtures_dir):
    inputs = annex7.load_inputs(fixtures_dir / "annex7")
    battery = annex7.Battery(Fraction(100), Fraction(0), Fraction(0), Fraction(10), Fraction(10))
    # t=5: 30 from the grid at CO2 factor 4 -> penalty 40 > 30; t=6: factor 3 -> 30.
    assert annex7.is_stable_interval(5, inputs, battery) is False
    assert annex7.is_stable_interval(6, inputs, battery) is True


def _write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def test_exact_arithmetic_has_no_rounding_residue(tmp_path):
    """0.1 + 0.2 covered by 0.3 of solar is balanced exactly (floats leave 5.6e-17)."""
    _write(tmp_path / "solar.csv", ["interval", "output"], [[1, "0.3"]])
    _write(tmp_path / "grid.csv", ["interval", "limit", "co2"], [[1, 0, 1]])
    _write(
        tmp_path / "battery.csv",
        ["capacity", "max_charge", "max_discharge", "initial_charge", "min_safe_level"],
        [[10, 0, 0, 0, 0]],
    )
    _write(
        tmp_path / "buildings.csv",
        ["id", "type", "interval", "base", "flex", "priority"],
        [["B1", "M", 1, "0.1", 0, 1], ["B2", "M", 1, "0.2", 0, 1]],
    )
    assert 0.1 + 0.2 - 0.3 > 0  # the float residue the original script was exposed to
    assert annex7.solve(tmp_path) == annex7.N_INTERVALS


def test_interval_out_of_range(tmp_path, fixtures_dir):
    for name in ("grid.csv", "battery.csv", "buildings.csv"):
        (tmp_path / name).write_bytes((fixtures_dir / "annex7" / name).read_bytes())
    _write(tmp_path / "solar.csv", ["interval", "output"], [[97, 1]])
    with pytest.raises(ValueError, match="outside"):
        annex7.load_inputs(tmp_path)


def test_cli(fixtures_dir, capsys):
    data = str(fixtures_dir / "annex7")
    assert annex7.main(["--data-dir", data]) == 0
    assert annex7.main(["--data-dir", data, "--discharge-in-unstable-intervals"]) == 0
    assert capsys.readouterr().out.split() == ["94", "93"]


def test_missing_battery_file(tmp_path, capsys):
    assert annex7.main(["--data-dir", str(tmp_path)]) == 1
    assert "not found" in capsys.readouterr().err
