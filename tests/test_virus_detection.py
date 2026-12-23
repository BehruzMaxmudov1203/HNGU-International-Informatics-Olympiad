from PIL import Image

import solve_virus_detection as virus

RED, GREEN, BLUE, BLACK, WHITE = (255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0), (255, 255, 255)


def _bmp(path, colors):
    img = Image.new("RGB", (len(colors), 1))
    img.putdata(colors)
    img.save(path, format="BMP")


def _scan(tmp_path):
    _bmp(tmp_path / "virus.bmp", [RED, GREEN, BLUE, RED])
    _bmp(tmp_path / "layer1.bmp", [WHITE, RED])
    _bmp(tmp_path / "layer2.bmp", [WHITE, BLACK])
    _bmp(tmp_path / "layer3.bmp", [GREEN, BLUE, RED])
    (tmp_path / "layer4.bmp").write_bytes(b"corrupt")
    return tmp_path


def test_color_shades(tmp_path):
    _bmp(tmp_path / "v.bmp", [RED, RED, GREEN])
    assert virus.get_color_shades(tmp_path / "v.bmp") == {RED, GREEN}


def test_scan_counts_matching_layers(tmp_path):
    shades, matches, total = virus.scan_folder(_scan(tmp_path))
    assert shades == {RED, GREEN, BLUE}
    assert total == 4  # virus.bmp excluded, corrupt file counted but not matched
    assert [(name, round(pct, 2)) for name, pct in matches] == [
        ("layer1.bmp", 33.33),
        ("layer3.bmp", 100.0),
    ]


def test_threshold(tmp_path):
    _, matches, _ = virus.scan_folder(_scan(tmp_path), threshold=50)
    assert [name for name, _ in matches] == ["layer3.bmp"]


def test_cli(tmp_path, capsys):
    assert virus.main([str(_scan(tmp_path))]) == 0
    assert capsys.readouterr().out.strip().endswith("Infected files: 2")


def test_cli_requires_reference_sample(tmp_path, capsys):
    assert virus.main([str(tmp_path)]) == 1
    assert "virus.bmp" in capsys.readouterr().err
