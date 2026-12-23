"""Interactive menu that runs the individual solution scripts.

Only the scripts listed in ``SCRIPTS`` can be started (fixed allow-list); each
one runs in a separate Python process with its default input paths.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SCRIPTS: dict[str, tuple[str, str]] = {
    "1": ("Annex 6: logistics solver", "solve_Annex6.py"),
    "2": ("Annex 7: energy solver", "solve_Annex7.py"),
    "3": ("Virus detection in BMP images", "solve_virus_detection.py"),
    "4": ("Youngest employee finder (.docx)", "find_youngest_employee.py"),
    "5": ("Caesar key finder (Annex 9)", "find_caesar_key.py"),
    "6": ("Sequence term a26 (linear recurrence)", "find_a26.py"),
    "7": ("Date extractor for binary files", "extract_dates_from_exe.py"),
}


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")  # noqa: S605 - constant command


def run_script(filename: str) -> int:
    """Run one allow-listed script and return its exit code."""
    path = ROOT / filename
    print(f"\n--- Running {filename} ---")
    result = subprocess.run([sys.executable, str(path)], check=False)  # noqa: S603
    if result.returncode != 0:
        print(f"\n[!] Script exited with code {result.returncode}")
    return result.returncode


def main() -> None:
    while True:
        clear_screen()
        print("=" * 50)
        print("   HNGU olympiad solutions - main menu")
        print("=" * 50)
        for key, (name, _) in SCRIPTS.items():
            print(f"{key}. {name}")
        print("0. Exit")
        print("-" * 50)

        choice = input(f"Select a task (0-{len(SCRIPTS)}): ").strip()
        if choice == "0":
            break
        if choice in SCRIPTS:
            run_script(SCRIPTS[choice][1])
        else:
            print("\n[!] Invalid choice.")
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
