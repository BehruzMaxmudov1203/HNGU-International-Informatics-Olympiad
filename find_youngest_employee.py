"""Find the youngest employee among .docx application forms.

Every ``.docx`` file in the input folder (default ``Scan3-20260415/`` next to
this script) is parsed with python-docx. The first date in the document text
(paragraphs and tables) is taken as the birth date, and the first run of two
or three capitalised words as the name (the file name is the fallback).

Only the final answer is printed; document contents are never echoed to the
console because the forms contain personal data.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from docx import Document

DEFAULT_FOLDER = Path(__file__).resolve().parent / "Scan3-20260415"

DATE_PATTERNS = (
    r"(\d{2}[./-]\d{2}[./-]\d{4})",  # 15.04.2000 or 15-04-2000
    r"(\d{4}[./-]\d{2}[./-]\d{2})",  # 2000-04-15
)
DATE_FORMATS = ("%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d")
# Two or three capitalised words; covers Turkmen and common Latin letters.
NAME_PATTERN = re.compile(
    r"([A-ZÄÇĞIÄÖŞÜÝŽ][^\s]{2,}\s+[A-ZÄÇĞIÄÖŞÜÝŽ][^\s]{2,}(?:\s+[A-ZÄÇĞIÄÖŞÜÝŽ][^\s]{2,})?)"
)


@dataclass(frozen=True)
class Employee:
    name: str
    birthdate: datetime
    file: str


def extract_date(text: str) -> datetime | None:
    """Return the first parseable date in ``text``."""
    for pattern in DATE_PATTERNS:
        for match in re.finditer(pattern, text):
            for fmt in DATE_FORMATS:
                try:
                    return datetime.strptime(match.group(1), fmt)
                except ValueError:
                    continue
    return None


def extract_name_from_filename(filename: str) -> str:
    return Path(filename).stem.replace("_", " ").replace("  ", " ").strip()


def extract_name_from_text(text: str) -> str | None:
    match = NAME_PATTERN.search(text)
    return match.group(1).strip() if match else None


def document_text(path: Path) -> str:
    """Return paragraph text followed by table rows (cells joined with ' | ')."""
    doc = Document(str(path))
    paragraphs = "\n".join(p.text for p in doc.paragraphs)
    tables = "".join(
        " | ".join(cell.text for cell in row.cells) + "\n"
        for table in doc.tables
        for row in table.rows
    )
    return paragraphs + "\n" + tables


def find_youngest(folder: Path) -> Employee | None:
    """Return the employee with the latest birth date (first file wins ties)."""
    youngest: Employee | None = None
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() != ".docx":
            continue
        try:
            text = document_text(path)
        except Exception as exc:  # noqa: BLE001 - one unreadable file must not stop the scan
            print(f"Could not read {path.name}: {type(exc).__name__}", file=sys.stderr)
            continue
        birthdate = extract_date(text)
        if birthdate is None:
            continue
        if youngest is None or birthdate > youngest.birthdate:
            name = extract_name_from_text(text) or extract_name_from_filename(path.name)
            youngest = Employee(name, birthdate, path.name)
    return youngest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", type=Path, default=DEFAULT_FOLDER)
    args = parser.parse_args(argv)
    if not args.folder.is_dir():
        print(f"error: folder not found: {args.folder}", file=sys.stderr)
        return 1
    youngest = find_youngest(args.folder)
    if youngest is None:
        print("No valid employee data found.")
        return 1
    print(f"Youngest employee: {youngest.name}")
    print(f"Birthdate: {youngest.birthdate:%d.%m.%Y}")
    print(f"File: {youngest.file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
