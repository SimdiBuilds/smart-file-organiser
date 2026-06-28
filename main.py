#!/usr/bin/env python3
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from organiser import load_rules, organise, setup_logging, undo


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="organiser",
        description="Smart File Organiser — sort your messy folders automatically.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python main.py ~/Downloads
  python main.py ~/Downloads --dry-run
  python main.py ~/Downloads --dest ~/Sorted --by-date
  python main.py ~/Downloads --config custom_rules.json --copy
  python main.py ~/Downloads --recursive
        """,
    )
    parser.add_argument("source", nargs="?", type=Path, default=Path("."),
                        help="Folder to organise (default: current directory)")
    parser.add_argument("--dest", "-d", type=Path, default=None,
                        help="Destination folder (default: organise in-place)")
    parser.add_argument("--dry-run", "-n", action="store_true",
                        help="Preview what would happen — no files are moved")
    parser.add_argument("--by-date", action="store_true",
                        help="Sub-sort into Year/Month folders inside each category")
    parser.add_argument("--copy", "-c", action="store_true",
                        help="Copy files instead of moving them")
    parser.add_argument("--recursive", "-r", action="store_true",
                        help="Also organise files inside sub-folders")
    parser.add_argument("--config", type=Path, default=None,
                        help="Path to a JSON file with custom extension → folder rules")
    parser.add_argument("--undo", type=Path, default=None, metavar="SESSION_FILE",
                        help="Reverse a previous run using its session JSON")
    parser.add_argument("--log-dir", type=Path, default=Path("logs"),
                        help="Where to write log files (default: ./logs)")
    return parser.parse_args()


def records_from_log(log_path: Path) -> list[dict]:
    records = []
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            for action in ("MOVE", "COPY"):
                if f"  {action}  " in line and "  →  " in line:
                    try:
                        after_action = line.split(f"  {action}  ", 1)[1]
                        src, dst = after_action.split("  →  ", 1)
                        records.append({"action": action, "source": src.strip(), "destination": dst.strip()})
                    except ValueError:
                        pass
    return records


def save_session(records: list[dict], log_dir: Path) -> None:
    if not records:
        return
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    session_path = log_dir / f"session_{ts}.json"
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(session_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    print(f"\n  Session saved → {session_path}")
    print(f"  To undo: python main.py --undo {session_path}")


def main() -> int:
    args = parse_args()
    logger = setup_logging(args.log_dir)

    if args.undo:
        if not args.undo.exists():
            logger.error("File not found: %s", args.undo)
            return 1
        records = json.load(open(args.undo)) if args.undo.suffix == ".json" else records_from_log(args.undo)
        if not records:
            logger.error("No records found in %s", args.undo)
            return 1
        logger.info("Undoing %d action(s)…", len(records))
        undo(records, logger, dry_run=args.dry_run)
        return 0

    source = args.source.expanduser().resolve()
    if not source.exists():
        logger.error("Source folder not found: %s", source)
        return 1

    dest = (args.dest or source).expanduser().resolve()
    rules = load_rules(args.config)

    logger.info("Source : %s", source)
    logger.info("Dest   : %s", dest)
    logger.info("Mode   : %s%s", "COPY" if args.copy else "MOVE", " (dry-run)" if args.dry_run else "")

    records = organise(
        source_dir=source,
        dest_dir=dest,
        rules=rules,
        logger=logger,
        dry_run=args.dry_run,
        by_date=args.by_date,
        move=not args.copy,
        recursive=args.recursive,
    )

    if not args.dry_run and records:
        save_session(records, args.log_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())