import extract_dates_from_exe as extract


def test_extract_strings_like_unix_strings():
    data = b"\x00\x01abc\x00abcd\x00\xffhello world\x7f"
    assert extract.extract_strings(data) == ["abcd", "hello world"]


def test_find_dates_sorted_and_unique():
    data = (
        b"MZ\x00\x00built 15.04.2026\x00\x90x01.02.2003y\x00again 15.04.2026\x00 1.2.2003 "
        b"\x00first 03.01.2026\x00"
    )
    # 'x01.02.2003y' has no word boundary and '1.2.2003' has single digits.
    assert extract.find_dates(data) == ["03.01.2026", "15.04.2026"]


def test_cli_reads_given_file(tmp_path, capsys):
    binary = tmp_path / "Project1.exe"
    binary.write_bytes(b"\x00\x00release 01.02.2003\x00\x00")
    assert extract.main([str(binary)]) == 0
    assert capsys.readouterr().out == "Found date(s):\n01.02.2003\n"


def test_cli_missing_file(tmp_path, capsys):
    assert extract.main([str(tmp_path / "missing.exe")]) == 1
    assert "not found" in capsys.readouterr().err


def test_default_path_is_relative_to_script():
    assert extract.DEFAULT_BINARY.parent.parent == extract.Path(extract.__file__).resolve().parent
