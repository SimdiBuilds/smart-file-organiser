"""
Tests for the smart file organiser.
Run with: python -m pytest tests/ -v
"""

import json
import logging
from pathlib import Path
import pytest

from organiser import (
    DEFAULT_RULES,
    get_category,
    load_rules,
    organise,
    safe_destination,
    undo,
)

logger = logging.getLogger("organiser")
logger.setLevel(logging.CRITICAL)  # silence output during tests


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def tmp_source(tmp_path):
    """A temp source folder with a handful of sample files."""
    src = tmp_path / "source"
    src.mkdir()
    files = [
        "photo.jpg", "clip.mp4", "report.pdf", "data.csv",
        "archive.zip", "script.py", "unknown.xyz",
    ]
    for name in files:
        (src / name).write_text(f"content of {name}")
    return src


@pytest.fixture
def tmp_dest(tmp_path):
    dest = tmp_path / "dest"
    dest.mkdir()
    return dest


# ──────────────────────────────────────────────
# Unit tests
# ──────────────────────────────────────────────

def test_get_category_known():
    assert get_category(Path("photo.jpg"), DEFAULT_RULES) == "Images"
    assert get_category(Path("clip.mp4"), DEFAULT_RULES) == "Videos"
    assert get_category(Path("report.pdf"), DEFAULT_RULES) == "Documents"
    assert get_category(Path("data.csv"), DEFAULT_RULES) == "Spreadsheets"
    assert get_category(Path("script.py"), DEFAULT_RULES) == "Code"


def test_get_category_case_insensitive():
    assert get_category(Path("PHOTO.JPG"), DEFAULT_RULES) == "Images"
    assert get_category(Path("CLIP.MP4"), DEFAULT_RULES) == "Videos"


def test_get_category_unknown():
    assert get_category(Path("file.xyz"), DEFAULT_RULES) == "Other"
    assert get_category(Path("no_extension"), DEFAULT_RULES) == "Other"


def test_load_rules_defaults():
    rules = load_rules(None)
    assert rules == DEFAULT_RULES


def test_load_rules_custom(tmp_path):
    cfg = tmp_path / "rules.json"
    cfg.write_text(json.dumps({".sketch": "Design", ".jpg": "MyPhotos"}))
    rules = load_rules(cfg)
    assert rules[".sketch"] == "Design"
    assert rules[".jpg"] == "MyPhotos"       # overrides default
    assert rules[".mp4"] == "Videos"         # default preserved


def test_safe_destination_no_collision(tmp_path):
    dest = safe_destination(tmp_path, "file.txt")
    assert dest == tmp_path / "file.txt"


def test_safe_destination_collision(tmp_path):
    (tmp_path / "file.txt").write_text("x")
    dest = safe_destination(tmp_path, "file.txt")
    assert dest == tmp_path / "file_1.txt"


def test_safe_destination_multiple_collisions(tmp_path):
    for i in ["file.txt", "file_1.txt", "file_2.txt"]:
        (tmp_path / i).write_text("x")
    dest = safe_destination(tmp_path, "file.txt")
    assert dest == tmp_path / "file_3.txt"


# ──────────────────────────────────────────────
# Integration tests
# ──────────────────────────────────────────────

def test_dry_run_moves_nothing(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger, dry_run=True)
    assert len(records) == 7
    # nothing was actually moved
    assert not any(Path(r["destination"]).exists() for r in records)


def test_organise_moves_files(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger, move=True)
    assert len(records) == 7
    for r in records:
        assert Path(r["destination"]).exists()
        assert not Path(r["source"]).exists()


def test_organise_copies_files(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger, move=False)
    for r in records:
        assert Path(r["destination"]).exists()
        assert Path(r["source"]).exists()  # original still there


def test_organise_by_date(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger, by_date=True)
    # destinations should include a year subfolder (e.g. Images/2024/01-January/)
    for r in records:
        parts = Path(r["destination"]).parts
        # at least category / year / month / filename
        assert len(parts) >= 4


def test_organise_creates_other_folder(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger)
    other_records = [r for r in records if "Other" in r["destination"]]
    assert len(other_records) == 1  # unknown.xyz


def test_undo_reverses_moves(tmp_source, tmp_dest):
    records = organise(tmp_source, tmp_dest, DEFAULT_RULES, logger, move=True)
    undo(records, logger)
    for r in records:
        assert Path(r["source"]).exists()
        assert not Path(r["destination"]).exists()


def test_organise_recursive(tmp_path):
    src = tmp_path / "src"
    nested = src / "subfolder"
    nested.mkdir(parents=True)
    (src / "top.jpg").write_text("img")
    (nested / "deep.pdf").write_text("doc")
    dest = tmp_path / "dest"
    dest.mkdir()

    records = organise(src, dest, DEFAULT_RULES, logger, recursive=True)
    assert len(records) == 2
    categories = {Path(r["destination"]).parent.name for r in records}
    assert "Images" in categories
    assert "Documents" in categories
