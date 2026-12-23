"""Find the 26th term of an integer sequence via an exact linear recurrence.

The task provides the first terms of a sequence and asks for a26 (1-based
indexing: a1 is the first given term). This script searches for a
homogeneous linear recurrence with constant coefficients

    a_n = c_1 * a_{n-1} + c_2 * a_{n-2} + ... + c_k * a_{n-k}

of the smallest order k (1 <= k <= --max-order) that reproduces *every*
known term. The coefficients are found with exact rational arithmetic
(``fractions.Fraction``) from an overdetermined linear system, i.e. there
must be strictly more equations than unknown coefficients, so that each fit
is checked against at least one term it was not forced to match. If no
order fits, the script fails loudly instead of extrapolating from an
unverified model.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from fractions import Fraction

# Terms as transcribed from the olympiad task (a1 .. a7).
SEQUENCE: tuple[int, ...] = (1, 0, 317, 3540, 21335, 72620, 240233)
TARGET_INDEX = 26  # 1-based: a26
DEFAULT_MAX_ORDER = 3


class NoRecurrenceError(ValueError):
    """Raised when no exact linear recurrence is consistent with the data."""


def _solve_exact(rows: list[list[Fraction]], rhs: list[Fraction]) -> list[Fraction] | None:
    """Solve ``rows @ x == rhs`` exactly by Gauss-Jordan elimination.

    Returns the unique solution, or ``None`` when the system is inconsistent
    or does not determine ``x`` uniquely (rank-deficient).
    """
    n_unknowns = len(rows[0])
    aug = [list(r) + [b] for r, b in zip(rows, rhs, strict=True)]
    pivot_row = 0
    for col in range(n_unknowns):
        pivot = next((r for r in range(pivot_row, len(aug)) if aug[r][col] != 0), None)
        if pivot is None:
            return None  # rank-deficient: coefficients are not uniquely determined
        aug[pivot_row], aug[pivot] = aug[pivot], aug[pivot_row]
        pivot_value = aug[pivot_row][col]
        aug[pivot_row] = [v / pivot_value for v in aug[pivot_row]]
        for r in range(len(aug)):
            if r != pivot_row and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [a - factor * p for a, p in zip(aug[r], aug[pivot_row], strict=True)]
        pivot_row += 1
    # Remaining rows read 0 == value; any non-zero value means inconsistency.
    if any(row[-1] != 0 for row in aug[pivot_row:]):
        return None
    return [aug[i][-1] for i in range(n_unknowns)]


def residuals(seq: Sequence[int], coefficients: Sequence[Fraction]) -> list[Fraction]:
    """Return ``predicted - actual`` for every term the recurrence can predict."""
    k = len(coefficients)
    return [
        sum(c * seq[n - j] for j, c in enumerate(coefficients, start=1)) - seq[n]
        for n in range(k, len(seq))
    ]


def fit_recurrence(seq: Sequence[int], order: int) -> tuple[Fraction, ...] | None:
    """Fit an order-``order`` recurrence exactly; return ``None`` if none fits.

    Requires an overdetermined system (more equations than coefficients);
    otherwise any data would be "fitted" and the result could not be checked.
    """
    if order < 1:
        raise ValueError("order must be >= 1")
    n_equations = len(seq) - order
    if n_equations <= order:
        raise ValueError(
            f"{len(seq)} terms are not enough to verify an order-{order} recurrence "
            f"(need at least {2 * order + 1})"
        )
    rows = [[Fraction(seq[n - j]) for j in range(1, order + 1)] for n in range(order, len(seq))]
    rhs = [Fraction(seq[n]) for n in range(order, len(seq))]
    solution = _solve_exact(rows, rhs)
    if solution is None:
        return None
    coefficients = tuple(solution)
    if any(r != 0 for r in residuals(seq, coefficients)):  # explicit check on all known terms
        return None
    return coefficients


def find_recurrence(seq: Sequence[int], max_order: int = DEFAULT_MAX_ORDER) -> tuple[Fraction, ...]:
    """Return the coefficients of the lowest-order exact recurrence.

    Raises:
        NoRecurrenceError: if no order in ``1..max_order`` reproduces all terms.
    """
    usable_max = min(max_order, (len(seq) - 1) // 2)
    if usable_max < 1:
        raise NoRecurrenceError(f"{len(seq)} terms are too few to verify any recurrence")
    for order in range(1, usable_max + 1):
        coefficients = fit_recurrence(seq, order)
        if coefficients is not None:
            return coefficients
    raise NoRecurrenceError(
        f"No linear recurrence with constant coefficients of order 1..{usable_max} "
        f"reproduces all {len(seq)} known terms; the requested term cannot be derived "
        "from these terms alone."
    )


def extend(seq: Sequence[int], coefficients: Sequence[Fraction], length: int) -> list[Fraction]:
    """Extend ``seq`` to ``length`` terms using exact arithmetic."""
    out = [Fraction(v) for v in seq]
    while len(out) < length:
        out.append(sum(c * out[-j] for j, c in enumerate(coefficients, start=1)))
    return out


def nth_term(seq: Sequence[int], index: int, max_order: int = DEFAULT_MAX_ORDER) -> Fraction:
    """Return a_index (1-based) of the sequence defined by the fitted recurrence."""
    if index < 1:
        raise ValueError("index is 1-based and must be >= 1")
    coefficients = find_recurrence(seq, max_order)
    return extend(seq, coefficients, index)[index - 1]


def _format_fraction(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else str(value)


def _parse_terms(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split(",") if part.strip())


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--terms",
        type=_parse_terms,
        default=SEQUENCE,
        help="comma-separated known terms a1,a2,... (default: the task's terms)",
    )
    parser.add_argument("--index", type=int, default=TARGET_INDEX, help="1-based term to compute")
    parser.add_argument("--max-order", type=int, default=DEFAULT_MAX_ORDER)
    args = parser.parse_args(argv)
    if args.index < 1:
        parser.error("--index is 1-based and must be >= 1")
    if args.max_order < 1:
        parser.error("--max-order must be >= 1")

    try:
        coefficients = find_recurrence(args.terms, args.max_order)
    except NoRecurrenceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    value = extend(args.terms, coefficients, args.index)[args.index - 1]
    shown = ", ".join(_format_fraction(c) for c in coefficients)
    print(f"recurrence order {len(coefficients)}, coefficients: [{shown}]", file=sys.stderr)
    print(_format_fraction(value))
    return 0


if __name__ == "__main__":
    sys.exit(main())
