import os
from pathlib import Path


class FileManager:
    table_paths = []
    directory_paths = []

    def __init__(self, cwd: Path):
        self.cwd = cwd

    def update_paths(self):
        self.table_paths = []
        self.directory_paths = []
        for root, dirs, files in os.walk(self.cwd / "Reports"):
            for name in files:
                if name.endswith(".xlsx"):
                    self.table_paths.append(Path(root) / name)
            for name in dirs:
                self.directory_paths.append(Path(root) / name)

    def get_file_paths(self) -> list[Path]:
        return self.table_paths

    def get_directory_paths(self) -> list[Path]:
        return self.directory_paths
