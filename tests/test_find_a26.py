from fractions import Fraction

import pytest

import find_a26

TRIBONACCI = [0, 0, 1, 1, 2, 4, 7, 13, 24]  # OEIS A000073, a(0)..a(8)


def test_tribonacci_recurrence_is_found_exactly():
    coefficients = find_a26.find_recurrence(TRIBONACCI)
    assert coefficients == (1, 1, 1)
    assert all(isinstance(c, Fraction) for c in coefficients)
    assert find_a26.residuals(TRIBONACCI, coefficients) == [0] * (len(TRIBONACCI) - 3)


def test_tribonacci_extrapolation():
    # A000073(25) = 755476; with 1-based indexing this is the 26th term.
    assert find_a26.nth_term(TRIBONACCI, 26) == 755476


def test_lowest_order_is_preferred():
    fibonacci = [1, 1, 2, 3, 5, 8, 13]
    assert find_a26.find_recurrence(fibonacci) == (1, 1)
    assert find_a26.nth_term(fibonacci, 10) == 55


def test_rational_coefficients_are_exact():
    seq = [2, 1]
    for _ in range(6):
        seq.append(Fraction(1, 2) * seq[-1] + 3 * seq[-2])
    assert find_a26.find_recurrence(seq) == (Fraction(1, 2), 3)


def test_bundled_sequence_has_no_verifiable_recurrence():
    with pytest.raises(find_a26.NoRecurrenceError):
        find_a26.find_recurrence(find_a26.SEQUENCE)


def test_original_three_equation_fit_does_not_reproduce_known_terms():
    """The original script solved only the equations for a4..a6 and never checked a7."""
    seq = find_a26.SEQUENCE
    rows = [[seq[n - 1], seq[n - 2], seq[n - 3]] for n in (3, 4, 5)]
    coefficients = find_a26._solve_exact(
        [[Fraction(v) for v in r] for r in rows], [Fraction(seq[n]) for n in (3, 4, 5)]
    )
    assert coefficients is not None
    assert any(c.denominator != 1 for c in coefficients)
    assert find_a26.residuals(seq, coefficients)[-1] != 0


def test_too_few_terms_for_order():
    with pytest.raises(ValueError):
        find_a26.fit_recurrence([1, 2, 3, 4], order=2)


def test_cli_fails_loudly_on_bundled_sequence(capsys):
    assert find_a26.main([]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "No linear recurrence" in captured.err


def test_cli_prints_term(capsys):
    assert find_a26.main(["--terms", "0,0,1,1,2,4,7,13,24"]) == 0
    assert capsys.readouterr().out.strip() == "755476"


@pytest.mark.parametrize("args", [["--index", "0"], ["--index", "-3"], ["--max-order", "0"]])
def test_cli_rejects_invalid_arguments(args, capsys):
    with pytest.raises(SystemExit) as exc:
        find_a26.main(["--terms", "0,0,1,1,2,4,7,13,24", *args])
    assert exc.value.code == 2
    assert "must be >= 1" in capsys.readouterr().err
