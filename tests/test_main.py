import subprocess
import sys

import pytest

import main


def test_menu_entries_point_to_existing_scripts():
    for _, filename in main.SCRIPTS.values():
        assert (main.ROOT / filename).is_file()


@pytest.mark.parametrize("filename", sorted({f for _, f in main.SCRIPTS.values()}))
def test_every_script_shows_help(filename):
    result = subprocess.run(
        [sys.executable, str(main.ROOT / filename), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout


def test_menu_runs_selected_script_and_exits(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(main, "clear_screen", lambda: None)
    monkeypatch.setattr(main, "run_script", lambda name: calls.append(name) or 0)
    answers = iter(["6", "", "x", "", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    main.main()
    assert calls == ["find_a26.py"]
    assert "Invalid choice" in capsys.readouterr().out


def test_no_hard_coded_user_paths():
    pattern = ("C:\\Users", "c:/Users", "c:\\Users", "/home/", "/Users/")
    for path in main.ROOT.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not any(p in text for p in pattern), path.name
