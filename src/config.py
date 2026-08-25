import sys
from pathlib import Path
from datetime import date


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    else:
        return Path(__file__).resolve().parent.parent


# Base dirs
BASE_DIR = get_base_dir()
CONFIG_DIR = BASE_DIR / "config"
LOG_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "Reports"

CONFIG_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

STAFF_FILE = CONFIG_DIR / "staff.xlsx"
LOG_FILE = LOG_DIR / f"{date.today().strftime("%d.%m.%Y")}.log"
