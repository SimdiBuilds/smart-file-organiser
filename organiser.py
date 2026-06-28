import shutil
import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Optional


DEFAULT_RULES: dict[str, str] = {
    ".jpg": "Images", ".jpeg": "Images", ".png": "Images",
    ".gif": "Images", ".bmp": "Images", ".svg": "Images",
    ".webp": "Images", ".heic": "Images", ".ico": "Images",

    ".mp4": "Videos", ".mov": "Videos", ".avi": "Videos",
    ".mkv": "Videos", ".wmv": "Videos", ".flv": "Videos", ".webm": "Videos",

    ".mp3": "Audio", ".wav": "Audio", ".flac": "Audio",
    ".aac": "Audio", ".ogg": "Audio", ".m4a": "Audio",

    ".pdf": "Documents", ".doc": "Documents", ".docx": "Documents",
    ".txt": "Documents", ".rtf": "Documents", ".odt": "Documents",

    ".xls": "Spreadsheets", ".xlsx": "Spreadsheets",
    ".csv": "Spreadsheets", ".ods": "Spreadsheets",

    ".ppt": "Presentations", ".pptx": "Presentations", ".odp": "Presentations",

    ".zip": "Archives", ".tar": "Archives", ".gz": "Archives",
    ".rar": "Archives", ".7z": "Archives", ".bz2": "Archives",

    ".py": "Code", ".js": "Code", ".ts": "Code", ".html": "Code",
    ".css": "Code", ".json": "Code", ".xml": "Code", ".sh": "Code",
    ".java": "Code", ".cpp": "Code", ".c": "Code", ".go": "Code",

    ".exe": "Programs", ".dmg": "Programs", ".pkg": "Programs",
    ".deb": "Programs", ".msi": "Programs", ".apk": "Programs",

    ".ttf": "Fonts", ".otf": "Fonts", ".woff": "Fonts", ".woff2": "Fonts",
}


def setup_logging(log_dir: Path) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = log_dir / f"organiser_{timestamp}.log"

    logger = logging.getLogger("organiser")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s"))

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(levelname)-8s  %(message)s"))

    logger.addHandler(fh)
    logger.addHandler(ch)
    logger.info("Log file: %s", log_path)
    return logger


def load_rules(config_path: Optional[Path]) -> dict[str, str]:
    rules = dict(DEFAULT_RULES)
    if config_path and config_path.exists():
        with open(config_path, encoding="utf-8") as f:
            custom = json.load(f)
        rules.update({k.lower(): v for k, v in custom.items()})
    return rules


def get_category(file: Path, rules: dict[str, str]) -> str:
    return rules.get(file.suffix.lower(), "Other")


def safe_destination(dest_dir: Path, filename: str) -> Path:
    # if a file with the same name already exists, append _1, _2, etc.
    dest = dest_dir / filename
    if not dest.exists():
        return dest
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def organise(
    source_dir: Path,
    dest_dir: Path,
    rules: dict[str, str],
    logger: logging.Logger,
    dry_run: bool = False,
    by_date: bool = False,
    move: bool = True,
    recursive: bool = False,
) -> list[dict]:
    action = "MOVE" if move else "COPY"
    records: list[dict] = []

    pattern = "**/*" if recursive else "*"
    files = [f for f in source_dir.glob(pattern) if f.is_file()]

    if not files:
        logger.warning("No files found in %s", source_dir)
        return records

    for file in files:
        category = get_category(file, rules)

        if by_date:
            mtime = datetime.fromtimestamp(file.stat().st_mtime)
            target_dir = dest_dir / category / mtime.strftime("%Y/%m-%B")
        else:
            target_dir = dest_dir / category

        destination = safe_destination(target_dir, file.name)
        records.append({"action": action, "source": str(file), "destination": str(destination)})

        if dry_run:
            logger.info("[DRY-RUN] %s  %s  →  %s", action, file.name, destination)
        else:
            target_dir.mkdir(parents=True, exist_ok=True)
            if move:
                shutil.move(str(file), destination)
            else:
                shutil.copy2(str(file), destination)
            logger.info("%s  %s  →  %s", action, file.name, destination)

    logger.info("Done. %d file(s) processed.", len(records))
    return records


def _remove_empty_dirs(dirs: set[Path], logger: logging.Logger, dry_run: bool) -> None:
    # delete children before parents by sorting longest path first
    for d in sorted(dirs, key=lambda p: len(p.parts), reverse=True):
        if not d.exists() or list(d.rglob("*")):
            continue
        if dry_run:
            logger.info("[DRY-RUN] RMDIR  %s", d)
        else:
            try:
                d.rmdir()
                logger.info("RMDIR  %s", d)
            except OSError as exc:
                logger.warning("Could not remove %s: %s", d, exc)


def undo(records: list[dict], logger: logging.Logger, dry_run: bool = False) -> None:
    created_dirs: set[Path] = set()

    for r in reversed(records):
        src = Path(r["destination"])
        dst = Path(r["source"])

        if not src.exists():
            logger.warning("Cannot undo — file not found: %s", src)
            continue

        created_dirs.add(src.parent)
        for parent in src.parent.parents:
            if str(parent) == str(dst.parent):
                break
            created_dirs.add(parent)

        if dry_run:
            logger.info("[DRY-RUN] UNDO  %s  →  %s", src.name, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), dst)
            logger.info("UNDO  %s  →  %s", src.name, dst)

    _remove_empty_dirs(created_dirs, logger, dry_run)
    logger.info("Undo complete.")