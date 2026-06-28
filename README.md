# Smart File Organiser

A Python CLI tool that automatically sorts any messy folder into clean, categorised subfolders — by file type, date, or custom rules you define. Supports dry-run preview, undo, recursive scanning, and full logging.

---

## Features

- **Auto-categorise** 50+ file extensions into folders like `Images`, `Videos`, `Documents`, `Code`, and more
- **Dry-run mode** — preview every action before anything moves
- **Undo** — reverse any previous run using its saved session file
- **Date-based sorting** — sub-sort into `Category/Year/Month` folders
- **Custom rules** — override or extend categories via a simple JSON config
- **Collision-safe** — never overwrites files; renames duplicates automatically (`report_1.pdf`, `report_2.pdf`, …)
- **Copy or move** — choose whether to keep originals in place
- **Recursive mode** — organise files inside sub-folders too
- **Full logging** — every action logged to a timestamped file in `logs/`

---

## Example Outcome

```
Before:
Downloads/
├── holiday.jpg
├── cv.pdf
├── budget.xlsx
├── project.zip
├── notes.txt
└── setup.exe

After: python main.py ~/Downloads
Downloads/
├── Images/       holiday.jpg
├── Documents/    cv.pdf  notes.txt
├── Spreadsheets/ budget.xlsx
├── Archives/     project.zip
└── Programs/     setup.exe
```

---

## Installation

**Requirements:** Python 3.10+. No third-party packages needed for the core tool.

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/smart-file-organiser.git
cd smart-file-organiser

# 2. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install test dependencies (only needed to run tests)
pip install pytest
```

---

## Usage

### Basic — sort a folder in-place

```bash
python main.py ~/Downloads
```

### Preview without moving anything

```bash
python main.py ~/Downloads --dry-run
```

### Sort into a separate destination folder

```bash
python main.py ~/Downloads --dest ~/Sorted
```

### Sub-sort by year and month

```bash
python main.py ~/Downloads --by-date
# Result: Images/2024/06-June/photo.jpg
```

### Copy files instead of moving them

```bash
python main.py ~/Downloads --copy
```

### Organise sub-folders too

```bash
python main.py ~/Downloads --recursive
```

### Use custom extension rules

```bash
python main.py ~/Downloads --config config.json
```

### Undo a previous run

```bash
python main.py --undo logs/session_2024-06-01_14-30-00.json
```

---

## All flags

| Flag | Short | Description |
|------|-------|-------------|
| `source` | — | Folder to organise (default: current directory) |
| `--dest` | `-d` | Destination folder (default: organise in-place) |
| `--dry-run` | `-n` | Preview only — no files are moved |
| `--by-date` | — | Sub-sort into Year/Month subfolders |
| `--copy` | `-c` | Copy files, keep originals |
| `--recursive` | `-r` | Include files in sub-folders |
| `--config` | — | Path to custom JSON rules file |
| `--undo` | — | Reverse a previous run (pass session JSON) |
| `--log-dir` | — | Where to save logs (default: `./logs`) |

---

## Custom rules (config.json)

Create a JSON file mapping file extensions to folder names:

```json
{
  ".sketch": "Design",
  ".fig":    "Design",
  ".md":     "Notes",
  ".sql":    "Databases",
  ".env":    "Config",
  ".jpg":    "MyPhotos"
}
```

Any extension in your config overrides the default. All other defaults still apply.

---

## Default categories

| Category | Extensions |
|----------|-----------|
| Images | `.jpg` `.jpeg` `.png` `.gif` `.bmp` `.svg` `.webp` `.heic` |
| Videos | `.mp4` `.mov` `.avi` `.mkv` `.wmv` `.flv` `.webm` |
| Audio | `.mp3` `.wav` `.flac` `.aac` `.ogg` `.m4a` |
| Documents | `.pdf` `.doc` `.docx` `.txt` `.rtf` `.odt` |
| Spreadsheets | `.xls` `.xlsx` `.csv` `.ods` |
| Presentations | `.ppt` `.pptx` `.odp` |
| Archives | `.zip` `.tar` `.gz` `.rar` `.7z` `.bz2` |
| Code | `.py` `.js` `.ts` `.html` `.css` `.json` `.sh` `.java` `.go` |
| Programs | `.exe` `.dmg` `.pkg` `.deb` `.msi` `.apk` |
| Fonts | `.ttf` `.otf` `.woff` `.woff2` |
| Other | anything not matched above |

---

## Running the tests

```bash
python -m pytest tests/ -v
```

All 15 tests should pass. The test suite covers: category detection, rule loading, collision handling, move, copy, dry-run, by-date, recursive, and undo.

---

## Project structure

```
smart-file-organiser/
├── main.py          # CLI entry point (argument parsing, session saving)
├── organiser.py     # Core logic (categorise, move/copy, undo, logging)
├── config.json      # Example custom rules
├── tests/
│   └── test_organiser.py
└── logs/            # Created automatically on first run
```

---

## Potential extensions

- Watch mode with `watchdog` — auto-organise files as they land in a folder
- GUI with `tkinter` — drag-and-drop folder picker
- Web interface with Flask — upload and organise via browser
- Scheduling — run automatically on a cron job or Windows Task Scheduler
- Duplicate detector — find and flag identical files before moving

---

## License

MIT — free to use, modify, and distribute.
