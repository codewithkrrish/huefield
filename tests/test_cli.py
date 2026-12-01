"""CLI tests: drive main() directly and check exit codes and files."""

import json

import pytest
from PIL import Image

from huefield.cli import main


def test_no_args_prints_help_and_exits_zero(capsys):
    assert main([]) == 0
    assert "huefield" in capsys.readouterr().out


def test_styles_lists_all_five(capsys):
    assert main(["styles"]) == 0
    out = capsys.readouterr().out
    for name in ("flow", "geo", "waves", "dots", "rings"):
        assert name in out


def test_palettes_lists_all_ten(capsys):
    assert main(["palettes"]) == 0
    out = capsys.readouterr().out
    for name in ("sunset", "forest", "ocean", "ember", "arctic", "candy", "mono", "neon", "sand", "ink"):
        assert name in out


def test_palettes_json_is_parseable(capsys):
    assert main(["palettes", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 10
    assert data[0]["name"] == "arctic"  # sorted by name
    assert data[0]["colors"]


def test_render_writes_file_and_reports_seed(capsys, tmp_path):
    out = tmp_path / "wall.png"
    assert main(["render", "--style", "dots", "--palette", "mono", "--seed", "4",
                 "--size", "200x300", "-o", str(out)]) == 0
    assert out.exists()
    assert Image.open(out).size == (200, 300)
    assert "seed=4" in capsys.readouterr().out


def test_render_without_seed_prints_the_seed_it_used(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["render", "--style", "rings", "--palette", "neon", "--size", "120x120"]) == 0
    out = capsys.readouterr().out
    assert "random seed" in out
    assert list(tmp_path.glob("huefield-rings-neon-*.png"))


def test_render_dry_run_writes_nothing(capsys, tmp_path):
    assert main(["render", "--style", "flow", "--seed", "1", "--size", "200x200",
                 "--dry-run"]) == 0
    assert "would render" in capsys.readouterr().out
    assert list(tmp_path.glob("*.png")) == []


def test_render_unknown_style_is_exit_2_not_traceback(capsys, tmp_path):
    code = main(["render", "--style", "smoke", "-o", str(tmp_path / "x.png")])
    assert code == 2
    err = capsys.readouterr().err
    assert "huefield: unknown style 'smoke'" in err
    assert "Traceback" not in err


def test_render_unknown_palette_is_exit_2(capsys, tmp_path):
    code = main(["render", "--palette", "nope", "-o", str(tmp_path / "x.png")])
    assert code == 2
    assert "unknown palette" in capsys.readouterr().err


def test_render_bad_size_is_exit_2(capsys, tmp_path):
    code = main(["render", "--size", "huge", "-o", str(tmp_path / "x.png")])
    assert code == 2
    assert "unknown size" in capsys.readouterr().err


def test_render_refuses_overwrite_without_force(capsys, tmp_path):
    out = tmp_path / "wall.png"
    assert main(["render", "--style", "dots", "--seed", "1", "--size", "100x100",
                 "-o", str(out)]) == 0
    code = main(["render", "--style", "dots", "--seed", "1", "--size", "100x100",
                 "-o", str(out)])
    assert code == 2
    assert "already exists" in capsys.readouterr().err
    # --force lets it through.
    assert main(["render", "--style", "dots", "--seed", "1", "--size", "100x100",
                 "-o", str(out), "--force"]) == 0


def test_batch_writes_count_files(capsys, tmp_path):
    assert main(["batch", "--style", "geo", "--palette", "sand", "--seed", "20",
                 "--count", "3", "--size", "100x150", "-o", str(tmp_path)]) == 0
    assert len(list(tmp_path.glob("*.png"))) == 3
    assert "3 wallpapers" in capsys.readouterr().out


def test_batch_dry_run_lists_files_without_writing(capsys, tmp_path):
    assert main(["batch", "--count", "2", "--dry-run", "-o", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "would write" in out
    assert list(tmp_path.glob("*.png")) == []


def test_batch_zero_count_is_exit_2(capsys, tmp_path):
    assert main(["batch", "--count", "0", "-o", str(tmp_path)]) == 2
