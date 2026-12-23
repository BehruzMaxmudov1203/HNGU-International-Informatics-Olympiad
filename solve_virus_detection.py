"""Count soil-layer BMP images that contain the virus colour shades.

The scan folder (default ``Scan-20260415/`` next to this script) must contain
``virus.bmp`` (the reference sample) and the layer images (``*.bmp``). An
image counts as infected when it contains at least ``--threshold`` percent of
the distinct RGB colours of ``virus.bmp``.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from PIL import Image

DEFAULT_SCAN_FOLDER = Path(__file__).resolve().parent / "Scan-20260415"
VIRUS_FILE = "virus.bmp"
DEFAULT_THRESHOLD = 0.5  # percent of the virus colour shades
EXPECTED_MAX_SHADES = 10
RGB = tuple[int, int, int]


def get_color_shades(image_path: Path) -> set[RGB]:
    """Return the set of distinct RGB colours in an image."""
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=rgb.width * rgb.height) or []
    return {color for _, color in colors}


def shade_match_percentage(image_path: Path, virus_shades: set[RGB]) -> float:
    """Percentage of ``virus_shades`` that occur in the image."""
    if not virus_shades:
        return 0.0
    present = get_color_shades(image_path) & virus_shades
    return len(present) / len(virus_shades) * 100


def scan_folder(
    folder: Path, threshold: float = DEFAULT_THRESHOLD
) -> tuple[set[RGB], list[tuple[str, float]], int]:
    """Return (virus shades, matching files with percentages, number of files scanned)."""
    virus_shades = get_color_shades(folder / VIRUS_FILE)
    layers = sorted(p for p in folder.glob("*.bmp") if p.name.lower() != VIRUS_FILE)
    matches = []
    for path in layers:
        try:
            pct = shade_match_percentage(path, virus_shades)
        except OSError as exc:
            print(f"  Could not read {path.name}: {exc}", file=sys.stderr)
            continue
        if pct >= threshold:
            matches.append((path.name, pct))
    return virus_shades, matches, len(layers)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", type=Path, default=DEFAULT_SCAN_FOLDER)
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="minimum percentage of virus shades (default: 0.5)",
    )
    args = parser.parse_args(argv)

    folder: Path = args.folder
    if not folder.is_dir():
        print(f"error: scan folder not found: {folder}", file=sys.stderr)
        return 1
    if not (folder / VIRUS_FILE).is_file():
        print(f"error: {VIRUS_FILE} (reference sample) not found in {folder}", file=sys.stderr)
        return 1

    virus_shades, matches, total = scan_folder(folder, args.threshold)
    print(f"Found {len(virus_shades)} distinct colour shades in {VIRUS_FILE}")
    if not virus_shades:
        print(f"error: no colour shades found in {VIRUS_FILE}", file=sys.stderr)
        return 1
    if len(virus_shades) <= 20:
        for i, color in enumerate(sorted(virus_shades), 1):
            print(f"  {i}. RGB{color}")
    if len(virus_shades) > EXPECTED_MAX_SHADES:
        print(f"warning: {len(virus_shades)} shades found (expected up to {EXPECTED_MAX_SHADES})")

    print(f"Scanned files: {total}; threshold: >= {args.threshold}% of virus shades")
    for name, pct in matches[:20]:
        print(f"  {name:20} - {pct:.2f}% match")
    print(f"Infected files: {len(matches)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
