"""Estimate the shift key of a Caesar-encrypted RTF text (Annex 9).

The RTF file stores the encrypted characters as ``\\uN`` escapes. The most
frequent code is assumed to be the encrypted space character (U+0020), so the
key is ``most_common_code - 32``. If the file has no ``\\uN`` escapes, all
non-ASCII characters are used instead.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

DEFAULT_RTF = Path(__file__).resolve().parent / "Annex9" / "Magtymguly_Shifrlenen_1000.rtf"
SPACE_CODE = 32
UNICODE_ESCAPE = re.compile(r"\\u(-?\d+)")


def character_codes(rtf: str) -> list[int]:
    """Return the ``\\uN`` code points of an RTF document (or non-ASCII characters)."""
    escapes = UNICODE_ESCAPE.findall(rtf)
    if escapes:
        return [int(u) for u in escapes]
    return [ord(c) for c in rtf if ord(c) > 127]


def find_key(codes: Sequence[int]) -> int:
    """Shift that maps the most frequent code to a space."""
    if not codes:
        raise ValueError("no Unicode codes found")
    most_common_code, _ = Counter(codes).most_common(1)[0]
    return most_common_code - SPACE_CODE


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("rtf", nargs="?", type=Path, default=DEFAULT_RTF)
    args = parser.parse_args(argv)
    if not args.rtf.is_file():
        print(f"error: file not found: {args.rtf}", file=sys.stderr)
        return 1
    rtf = args.rtf.read_text(encoding="utf-8", errors="ignore")
    try:
        print(find_key(character_codes(rtf)))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
