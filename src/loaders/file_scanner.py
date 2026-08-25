import os
from pathlib import Path

from loguru import logger

from src.config import REPORTS_DIR


class FileScanner:
    def __init__(self) -> None:
        self.table_paths = []

    def update_paths(self) -> None:
        self.table_paths = []
        for root, _, files in os.walk(REPORTS_DIR):
            for name in files:
                if name.endswith(".xlsx") and not name.startswith("~"):
                    self.table_paths.append(Path(root) / name)
        logger.info(f"Найдено {len(self.table_paths)} таблиц")

    def get_paths(self) -> list[Path]:
        return self.table_paths
