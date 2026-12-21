from datetime import datetime

from docx import Document

import find_youngest_employee as fye


def _form(path, name, birthdate, secret="Passport AB1234567"):
    doc = Document()
    doc.add_paragraph("Application form")
    doc.add_paragraph(f"{name}")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "date of birth"
    table.cell(0, 1).text = birthdate
    table.cell(1, 0).text = "document"
    table.cell(1, 1).text = secret
    doc.save(path)


def test_extract_date_formats():
    assert fye.extract_date("born 15.04.2000") == datetime(2000, 4, 15)
    assert fye.extract_date("born 2001-02-03") == datetime(2001, 2, 3)
    assert fye.extract_date("no date") is None


def test_finds_youngest(tmp_path):
    _form(tmp_path / "a.docx", "Aman Durdyyew", "01.01.1990")
    _form(tmp_path / "b.docx", "Maya Annayewa", "2001-05-20")
    _form(tmp_path / "c.docx", "Serdar Orazow", "15.03.1999")
    (tmp_path / "notes.txt").write_text("31.12.2010")
    youngest = fye.find_youngest(tmp_path)
    assert youngest == fye.Employee("Maya Annayewa", datetime(2001, 5, 20), "b.docx")


def test_unreadable_file_is_skipped(tmp_path, capsys):
    (tmp_path / "broken.docx").write_bytes(b"not a zip file")
    _form(tmp_path / "ok.docx", "Aman Durdyyew", "01.01.1990")
    assert fye.find_youngest(tmp_path).file == "ok.docx"
    assert "broken.docx" in capsys.readouterr().err


def test_cli_prints_only_the_answer(tmp_path, capsys):
    _form(tmp_path / "a.docx", "Aman Durdyyew", "01.01.1990")
    assert fye.main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "Youngest employee: Aman Durdyyew",
        "Birthdate: 01.01.1990",
        "File: a.docx",
    ]
    assert "Passport" not in out  # document contents are never echoed


def test_cli_missing_folder(tmp_path, capsys):
    assert fye.main([str(tmp_path / "missing")]) == 1
    assert "not found" in capsys.readouterr().err
