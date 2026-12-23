import pytest

import find_caesar_key as caesar


def test_key_from_rtf_unicode_escapes():
    key = 1000
    text = "it is a day of the year to go"
    rtf = "{\\rtf1 " + "".join(f"\\u{ord(c) + key}?" for c in text) + "}"
    assert caesar.find_key(caesar.character_codes(rtf)) == key


def test_fallback_to_non_ascii_characters():
    assert caesar.character_codes("ab\u0430\u0431") == [0x430, 0x431]


def test_no_codes():
    with pytest.raises(ValueError):
        caesar.find_key([])


def test_cli(tmp_path, capsys):
    rtf = tmp_path / "text.rtf"
    rtf.write_text("{\\rtf1 \\u1032?\\u1032?\\u1100?}", encoding="utf-8")
    assert caesar.main([str(rtf)]) == 0
    assert capsys.readouterr().out == "1000\n"
