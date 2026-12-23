"""Find dd.mm.yyyy date strings inside a binary file (e.g. a Windows .exe).

The file is only read as bytes; it is never executed. Printable ASCII runs of
at least ``MIN_LENGTH`` characters are extracted (like the Unix ``strings``
tool) and searched for dates.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

DEFAULT_BINARY = Path(__file__).resolve().parent / "File_zip_extracted" / "Project1.exe"
MIN_LENGTH = 4
DATE_PATTERN = re.compile(rb"\b\d{2}\.\d{2}\.\d{4}\b")


def extract_strings(data: bytes, min_length: int = MIN_LENGTH) -> list[str]:
    """Return printable ASCII runs of at least ``min_length`` bytes."""
    pattern = re.compile(rb"[\x20-\x7e]{%d,}" % min_length)
    return [m.group().decode("ascii") for m in pattern.finditer(data)]


def find_dates(data: bytes) -> list[str]:
    """Return the sorted, de-duplicated dd.mm.yyyy strings found in ``data``."""
    found = {
        match.decode("ascii")
        for s in extract_strings(data)
        for match in DATE_PATTERN.findall(s.encode("ascii"))
    }
    return sorted(found)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("binary", nargs="?", type=Path, default=DEFAULT_BINARY)
    args = parser.parse_args(argv)
    if not args.binary.is_file():
        print(f"error: file not found: {args.binary}", file=sys.stderr)
        return 1
    dates = find_dates(args.binary.read_bytes())
    if dates:
        print("Found date(s):")
        print("\n".join(dates))
    else:
        print("No date patterns found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
