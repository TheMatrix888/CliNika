from tables import *
from loguru import logger
import re

ALIASES = {
    DailyCash: [
        "наличка",
        "нал",
        "наличка узи",
        "нал узи",
        "наличка хижа",
        "наличка хижа мб",
        "наличка мб"
    ],
    DailyCashless: [
        "безнал",
        "безнал узи",
        "безнал хижа",
        "безнал мб",
        "безнал хижа мб"
    ],
    CurrentAccount: [
        "raschetnyj_schet"
    ],
    Salaries: [
        "итоги"
    ],
    FeedStock: [
        "корма наличие"
    ],
    MedicineStock: [
        "препараты наличие"
    ]
}


class TableRegistry:
    unique_tables: dict[type, Table | None] = {
        CurrentAccount: None,
        Salaries: None,
        FeedStock: None,
        MedicineStock: None
    }

    daily_tables = {
        DailyCash: [],
        DailyCashless: []
    }

    def _normalize_filename(self, filename: str) -> str:
        filename = filename.lower()
        filename = re.sub(r"\d", " ", filename)  # remove numbers
        filename = re.sub(r"[^\w\s]", " ", filename)  # remove special symbols
        filename = re.sub(r"\s+", " ", filename)  # remove spaces
        return filename.strip()

    def _resolve_table_class(self, table_name: str):
        table_name = self._normalize_filename(table_name)
        for table_class, table_namings in ALIASES.items():
            for naming in table_namings:
                if naming == table_name:
                    logger.debug(f"\"{table_name}\" is identified as {naming}")
                    return table_class
        return None

    def add_table(self, path: Path):
        table_class = self._resolve_table_class(path.stem)
        if table_class is None:
            logger.warning(f"Таблица по пути {path} не распознана и не будет учтена")
            return

        if table_class.unique:
            if self.unique_tables[table_class]:
                logger.warning(f"Дубликат таблицы {table_class.__name__} по пути {path}, не будет учтён")
                return
            self.unique_tables[table_class] = table_class(path)
        else:
            self.daily_tables[table_class].append(table_class(path))

    def check_integrity(self):
        integrity = True
        for table_class, table in self.unique_tables.items():
            if table is None:
                logger.error(f"Не найдено таблицы {table_class.__name__}")
                integrity = False
        if integrity:
            logger.info(f"Найдены все необходимые таблицы")
        return integrity

    def reset(self):
        self.unique_tables: dict[type, Table | None] = {
            CurrentAccount: None,
            Salaries: None,
            FeedStock: None,
            MedicineStock: None
        }
        self.daily_tables = {
            DailyCash: [],
            DailyCashless: []
        }
