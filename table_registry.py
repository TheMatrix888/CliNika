from datetime import timedelta, date
from collections import defaultdict
from tables import *
from loguru import logger
import re

from tables import DailyTable, UniqueTable, DailyCash, DailyCashUS, DailyCashless, DailyCashlessUS, \
    CurrentAccount, Salaries, FeedStock, MedicineStock, normalize_person

ALIASES = {
    DailyCash: [
        "наличка",
        "нал",
        "наличка мб",
        "наличка хижа",
        "наличка хижа мб",
    ],
    DailyCashUS: [
        "наличка узи",
        "нал узи",
    ],
    DailyCashless: [
        "безнал",
        "безнал мб",
        "безнал хижа",
        "безнал хижа мб",
    ],
    DailyCashlessUS: [
        "безнал узи",
    ],
    CurrentAccount: [
        "raschetnyj_schet",
    ],
    Salaries: [
        "итоги",
    ],
    FeedStock: [
        "корма наличие",
    ],
    MedicineStock: [
        "препараты наличие",
    ],
}


class TableRegistry:
    def __init__(self):
        self.unique_tables: dict[type, UniqueTable | None] = {}
        self.daily_tables: dict[date, list[DailyTable]] = defaultdict(list)
        self.reset()

    @staticmethod
    def _normalize_filename(filename: str) -> str:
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

    def reset(self) -> None:
        self.unique_tables = {
            CurrentAccount: None,
            Salaries: None,
            FeedStock: None,
            MedicineStock: None
        }
        self.daily_tables = defaultdict(list)

    def add_table(self, path: Path) -> None:
        table_class = self._resolve_table_class(path.stem)
        if table_class is None:
            logger.warning(f"Таблица по пути {path} не распознана и не будет учтена")
            return
        table_instance = table_class(path)
        if issubclass(table_class, UniqueTable):
            if self.unique_tables[table_class]:
                logger.warning(f"Дубликат таблицы {table_class.__name__} по пути {path}")
                return
            self.unique_tables[table_class] = table_instance
        else:
            folder_date = (table_instance.date_from_folder.date()
                           if table_instance.date_from_folder else None)

            if not folder_date:
                logger.error(f"Не удалось определить дату папки для {path}")
                return
            self.daily_tables[folder_date].append(table_instance)

    def is_valid(self, silent: bool = False) -> bool:
        valid = True
        if not silent:
            def count_type(cls):
                return sum(
                    1
                    for tables in self.daily_tables.values()
                    for table in tables
                    if isinstance(table, cls)
                )
            cash_tables = count_type(DailyCash)
            cash_us_tables = count_type(DailyCashUS)
            cashless_tables = count_type(DailyCashless)
            cashless_us_tables = count_type(DailyCashlessUS)
            logger.info(
                f"Найдено таблиц:\n"
                f"нал - {cash_tables}\n"
                f"нал узи - {cash_us_tables}\n"
                f"безнал - {cashless_tables}\n"
                f"безнал узи - {cashless_us_tables}"
            )
        for table_class, table in self.unique_tables.items():
            if table is None:
                if not silent:
                    logger.error(f"Не найдено таблицы {table_class.__name__}")
                valid = False
        if valid and not silent:
            logger.info(f"Найдены все необходимые таблицы")
        return valid

    def load_tables(self) -> bool:
        valid = True
        for tables in self.daily_tables.values():
            for table in tables:
                table.load()
                if not table.is_valid():
                    valid = False

        self.unique_tables[Salaries].load()
        if not self.unique_tables[Salaries].is_valid():
            valid = False

        return valid

    def start_date(self) -> date | None:
        salaries = self.unique_tables.get(Salaries)
        if salaries and salaries.last_date:
            last = salaries.last_date
            last_d = last.date() if hasattr(last, "date") else last
            return last_d + timedelta(days=1)
        return min(self.daily_tables.keys()) if self.daily_tables else None

    def end_date(self) -> date | None:
        return max(self.daily_tables.keys()) if self.daily_tables else None

    def fill_tables(self):
        current_date = self.start_date()
        end_date = self.end_date()
        salaries_table = self.unique_tables.get(Salaries)
        if not salaries_table:
            logger.error("Таблица зарплат не найдена!")
            return

        cur = current_date.date() if hasattr(current_date, "date") else current_date
        end = end_date.date() if hasattr(end_date, "date") else end_date

        if not cur or not end or cur > end:
            logger.warning(f"Нет новых дат для заполнения (текущая: {cur}, последняя: {end})")
            return

        salaries_table.open()
        records_count = 0

        while cur <= end:
            day_tables = self.daily_tables.get(cur, [])
            if not day_tables:
                cur += timedelta(days=1)
                logger.warning(f"Пропущена дата {cur.date()} - нету ежедневных таблиц с этой датой")
                continue

            day_doctors = defaultdict(lambda: {"cash": 0.0, "cashless": 0.0})
            day_admins = defaultdict(lambda: {"cash": 0.0, "cashless": 0.0})
            active_admin = None

            # TODO Change using ALIASES
            for table in day_tables:
                is_cash = isinstance(table, (DailyCash, DailyCashUS)) or (
                    "нал" in table.path.stem.lower() and "безнал" not in table.path.stem.lower()
                )

                norm_doctor = normalize_person(table.doctor)
                norm_admin = normalize_person(table.admin)

                # If doctor worked alone (not Хижа), doctor is acting admin
                if norm_doctor and not table.admin and "хижа" not in str(table.doctor).lower():
                    norm_admin = norm_doctor

                if norm_admin:
                    active_admin = norm_admin

                if norm_doctor:
                    if is_cash:
                        day_doctors[norm_doctor]["cash"] += float(table.doctor_salary or 0)
                    else:
                        day_doctors[norm_doctor]["cashless"] += float(table.doctor_salary or 0)

                target_adm = norm_admin or active_admin
                if target_adm:
                    if is_cash:
                        day_admins[target_adm]["cash"] += float(getattr(table, "admin_pharmacy_bonus", 0) or 0)
                    else:
                        adm_cashless = float(table.admin_salary or getattr(table, "admin_pharmacy_bonus", 0) or 0)
                        day_admins[target_adm]["cashless"] += adm_cashless

            day_staff = defaultdict(lambda: {"cash": 0.0, "cashless": 0.0})

            # Process doctors and apply salary thresholds
            for doc_name, sal in day_doctors.items():
                cash = sal["cash"]
                cashless = sal["cashless"]
                total = cash + cashless
                threshold = 1500 if doc_name == "Вячеслав" else 2000
                if total > 0 and total < threshold:
                    cash += (threshold - total)
                day_staff[doc_name]["cash"] += cash
                day_staff[doc_name]["cashless"] += cashless

            # Process admins: Add 2500 base salary once per day to active admin
            if active_admin:
                day_admins[active_admin]["cash"] += 2500.0

            for admin_name, sal in day_admins.items():
                day_staff[admin_name]["cash"] += sal["cash"]
                day_staff[admin_name]["cashless"] += sal["cashless"]

            salaries_table.add_record(cur, day_staff)
            records_count += 1
            logger.info(f"Заполнена дата: {cur:%d.%m.%Y}")

            cur += timedelta(days=1)

        salaries_table.save()
        salaries_table.close()
        logger.info("")
        logger.info(f"Таблица Итоги успешно заполнена! Добавлено записей: {records_count}")
