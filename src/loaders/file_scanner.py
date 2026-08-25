from pathlib import Path
from loguru import logger


class FileScanner:
    def __init__(self, reports_dir: Path) -> None:
        self.table_paths: list[Path] = []
        self.reports_dir = reports_dir

    def update_paths(self) -> None:
        self.table_paths = [
            path for path in self.reports_dir.rglob("*.xlsx")
            if not path.name.startswith("~")
        ]
        logger.info(f"Найдено {len(self.table_paths)} таблиц")

    def get_paths(self) -> list[Path]:
        return self.table_paths
