from pathlib import Path
from loguru import logger
from src.config import REPORTS_DIR


class FileScanner:
    def __init__(self) -> None:
        self.table_paths: list[Path] = []

    def update_paths(self) -> None:
        self.table_paths = [
            path for path in REPORTS_DIR.rglob("*.xlsx")
            if not path.name.startswith("~")
        ]
        logger.info(f"Найдено {len(self.table_paths)} таблиц")

    def get_paths(self) -> list[Path]:
        return self.table_paths
