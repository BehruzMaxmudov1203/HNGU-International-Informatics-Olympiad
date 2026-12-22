import csv
import shutil
from fractions import Fraction

import pytest

import solve_Annex6 as annex6


@pytest.fixture
def problem(fixtures_dir):
    return annex6.load_problem(fixtures_dir / "annex6")


def test_shortest_paths_prefer_lower_co2_on_equal_distance(problem):
    costs = annex6.shortest_paths(problem.graph, problem.warehouse)
    # W-H1 direct is (10, 10); W-A-H1 has the same distance and less CO2.
    assert costs["H1"] == (10, 5)
    # The blocked road W-R2 is ignored, so R2 is reached via R1.
    assert costs["R2"] == (25, 16)
    assert "X1" not in costs  # no road


def test_shortest_paths_update_a_node_reached_later_by_a_shorter_path():
    graph = {
        "s": [("a", Fraction(5), Fraction(0)), ("b", Fraction(1), Fraction(0))],
        "b": [("a", Fraction(1), Fraction(0))],
        "a": [("t", Fraction(1), Fraction(0))],
    }
    assert annex6.shortest_paths(graph, "s")["t"] == (3, 0)


def test_best_assignment_per_demand(problem):
    chosen = {a.node: a for a in annex6.best_assignments(problem)}
    assert set(chosen) == {"H1", "S1", "R1", "R2"}  # X1 unreachable, cold R1 demand expires
    assert (chosen["H1"].vehicle, chosen["H1"].trips, chosen["H1"].total_co2) == ("V2", 3, 30)
    assert (chosen["S1"].vehicle, chosen["S1"].total_co2) == ("V1", 4)
    assert (chosen["R1"].vehicle, chosen["R1"].total_co2) == ("V1", 60)  # V2 exceeds fuel
    assert chosen["R2"].vehicle == "V1"  # tie on (CO2, distance): first vehicle in file order


@pytest.mark.parametrize(
    ("limit", "expected"), [(800, 4), (70, 3), (65, 2), (33, 1), (29, 1), (3, 0)]
)
def test_greedy_service_order_and_limit(fixtures_dir, limit, expected):
    # Expected values were also produced by the original script on the same files.
    assert annex6.solve(fixtures_dir / "annex6", Fraction(limit)) == expected


def test_service_order_is_numeric_type_rank(problem):
    served = annex6.greedy_service(annex6.best_assignments(problem), Fraction(800))
    assert [a.node for a in served] == ["H1", "S1", "R2", "R1"]


def test_cli_output(fixtures_dir, capsys):
    assert annex6.main(["--data-dir", str(fixtures_dir / "annex6")]) == 0
    assert capsys.readouterr().out == "4\n"


def test_missing_input_reports_error(tmp_path, capsys):
    assert annex6.main(["--data-dir", str(tmp_path)]) == 1
    assert "not found" in capsys.readouterr().err


def test_missing_warehouse_is_an_error(fixtures_dir, tmp_path):
    shutil.copytree(fixtures_dir / "annex6", tmp_path / "data")
    nodes = tmp_path / "data" / "nodes.csv"
    rows = list(csv.reader(nodes.open()))
    rows = [rows[0]] + [r for r in rows[1:] if r[1] != "W"]
    with nodes.open("w", newline="") as f:
        csv.writer(f).writerows(rows)
    with pytest.raises(ValueError, match="warehouse"):
        annex6.solve(tmp_path / "data")
