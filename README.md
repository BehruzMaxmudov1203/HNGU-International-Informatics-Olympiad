<img src="docs/diploma_redacted.jpg" alt="Olympiad diploma of Behruz Maxmudov, with the father's name, the rector's signature and the university seal covered" />

# Solutions: IV Open International Internet Olympiad in Informatics of University Students (2026)

This repository contains my solutions for the IV Open International Internet Olympiad in Informatics of University Students (2026).

## Achievement

Third place, individual ranking (Ashgabat, Turkmenistan, 15–16 April 2026), as a student of the National University of Uzbekistan named after Mirzo Ulugbek.

The diploma was issued by the Yagshygeldi Kakayev International Oil and Gas University, Ministry of Education of Turkmenistan.

The image at the top is a copy of the diploma in which the father's name, the rector's signature and the university seal are covered.

## Tasks and scripts

Each script is standalone. Input files are read from a folder next to the script by default; every path can be overridden on the command line (`python <script> --help`).

| Script | Task | Default input | Output |
| --- | --- | --- | --- |
| `solve_Annex6.py` | Annex 6, delivery planning: shortest paths from the warehouse (distance, then CO2), vehicle feasibility (capacity, cooling for medicine, expiry, opening hours, fuel), greedy service by destination type and priority under a CO2 limit (default 800, `--co2-limit`) | `Annex6-20260415/` with `nodes.csv`, `roads.csv`, `vehicles.csv`, `demand.csv` | number of destinations served |
| `solve_Annex7.py` | Annex 7, microgrid stability: 96 intervals, load covered by solar, then battery, then grid; flexible L/C load curtailed when needed; grid CO2 penalty limit | `Annex7-20260415/` with `solar.csv`, `grid.csv`, `battery.csv`, `buildings.csv` | number of stable intervals |
| `solve_virus_detection.py` | Count BMP layer images that contain at least 0.5% (`--threshold`) of the distinct colours of `virus.bmp` | `Scan-20260415/` | number of infected images |
| `find_youngest_employee.py` | Find the latest birth date in `.docx` application forms (python-docx), with a name heuristic | `Scan3-20260415/` | name, birth date and file of the youngest employee |
| `find_caesar_key.py` | Estimate a Caesar shift in an RTF file, assuming the most frequent character is a space | `Annex9/Magtymguly_Shifrlenen_1000.rtf` | shift key |
| `find_a26.py` | Term a26 of a sequence via the lowest-order exact linear recurrence that reproduces all known terms (exact rational arithmetic) | terms in the script or `--terms` | a26, or an error if no recurrence fits |
| `extract_dates_from_exe.py` | Find `dd.mm.yyyy` strings in a binary file (read as bytes, never executed) | `File_zip_extracted/Project1.exe` | dates found |
| `main.py` | Menu that runs any of the scripts above | none | none |

The task statements and input files are not part of this repository (the input folders are listed in `.gitignore`). The code as it was before the December 2026 revision is at commit [`0b25267`](https://github.com/BehruzMaxmudov1203/HNGU-International-Informatics-Olympiad/tree/0b25267).

## Setup

Requires Python 3.11 or newer (CI tests 3.11 and 3.12). A separate CI job runs `pip-audit` on the runtime dependencies and fails when any of them has a known vulnerability.

```bash
git clone https://github.com/BehruzMaxmudov1203/HNGU-International-Informatics-Olympiad.git
cd HNGU-International-Informatics-Olympiad
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # python-docx and Pillow
```

## Running the scripts

```bash
python main.py                                     # interactive menu
python solve_Annex6.py --data-dir path/to/Annex6-20260415
python solve_Annex7.py --data-dir path/to/Annex7-20260415
python solve_virus_detection.py path/to/Scan-20260415
python find_youngest_employee.py path/to/Scan3-20260415
python find_caesar_key.py path/to/file.rtf
python find_a26.py --terms 0,0,1,1,2,4,7,13,24     # prints 755476 (Tribonacci)
python extract_dates_from_exe.py path/to/file.exe
```

## Tests and checks

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest --cov
```

The tests use small hand-made inputs in `tests/fixtures/` and temporary files; they cover the solvers, the recurrence search and the helper scripts. The workflow in `.github/workflows/tests.yml` runs the same checks on Python 3.11 and 3.12.

## Known limitations

- **No official expected outputs.** The task statements, the original input files and the official answers are not in the repository, so no script output has been checked against an official answer. The tests check the implemented rules on hand-made inputs.
- **`find_a26.py`:** no linear recurrence with constant coefficients of order 1 to 3 reproduces all seven terms stored in the script, so the script now exits with an error instead of printing a value. The earlier version fitted a recurrence to three equations without checking it; that recurrence predicts -6019.17 for the seventh term, whose given value is 240233. The rule that defines the sequence has to come from the task statement.
- **`solve_Annex7.py`:** in an interval whose load stays unmet, the submitted solution does not subtract the energy it would have drawn from the battery. The default keeps that rule; `--discharge-in-unstable-intervals` applies the alternative rule, which subtracts it. Which rule the task intended is not known.
- **Exact arithmetic:** `solve_Annex6.py` and `solve_Annex7.py` now compute with exact fractions instead of floats. At boundary values, for example a load that solar output covers exactly, results can differ from the float-based version.
- **`solve_Annex6.py`:** the rules (time windows, round trips, greedy order, CO2 limit of 800) are those of the original solution and have not been re-checked against the statement.
- **Heuristics:** `find_youngest_employee.py` takes the first date and the first two or three capitalised words of each form; `find_caesar_key.py` assumes the most frequent character is a space.

## Authorship and AI assistance

The December 2026 revision (exact recurrence check in `find_a26.py`, solver refactoring with exact arithmetic and an optional alternative Annex 7 battery rule, removal of local paths and personal-data output, tests, CI and this README) was implemented with an AI coding assistant (Claude); the commits carry a `Co-Authored-By` trailer.
