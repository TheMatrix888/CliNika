from abc import abstractmethod, ABC
from pathlib import Path
from typing import Any

from loguru import logger
from openpyxl import Workbook
from openpyxl.reader.excel import load_workbook

from src.config import STAFF_FILE
from src.models import DailyReport, SalaryReport, Employee

import re
from datetime import datetime, date


def normalize_filename(filename: str) -> str:
    filename = filename.lower()
    filename = re.sub(r"\d", " ", filename)
    filename = re.sub(r"[^\w\s]", " ", filename)
    filename = re.sub(r"\s+", " ", filename)
    return filename.strip()


def matches_tags(filename: str, tags: list[str]) -> bool:
    for word in normalize_filename(filename).split():
        for tag in tags:
            if word.lower() == tag:
                return True
    return False


def try_load_workbook(path: Path, error_message: str) -> Workbook | None:
    try:
        wb = load_workbook(path, read_only=True, data_only=True)
        return wb
    except PermissionError:
        logger.error(error_message)
    return None


def resolve_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        return None
    value_str = str(value).strip()

    # DD.MM.YYYY
    match = re.search(r"(\d{2})[./\-](\d{2})[./\-](\d{4})", value_str)
    if match:
        day, month, year = match.groups()
        return date(int(year), int(month), int(day))

    # DD.MM.YY
    match = re.search(r"(\d{2})[./\-](\d{2})[./\-](\d{2})", value_str)
    if match:
        day, month, year = match.groups()
        return date(2000 + int(year), int(month), int(day))

    # ISO YYYY-MM-DD
    match = re.search(r"(\d{4})[./\-](\d{2})[./\-](\d{2})", value_str)
    if match:
        year, month, day = match.groups()
        return date(int(year), int(month), int(day))
    return None


class StaffConfigParser:
    @staticmethod
    def parse() -> list[Employee] | None:
        try:
            wb = try_load_workbook(STAFF_FILE, f"Закройте файл {STAFF_FILE.stem} и перезагрузите программу")
        except FileNotFoundError:
            logger.error("Не найден staff.xlsx, добавьте таблицу в папку config и перезагрузите программу")
            return None

        if not wb:
            return None
        ws = wb.active
        employees: list[Employee] = []
        for name, aliases_raw, min_salary, position in ws.iter_rows(2, max_col=4, values_only=True):
            if not name:
                continue

            aliases_clean = [
                a.strip()
                for a in str(aliases_raw).lower().split(",")
                if a.strip()
            ]

            employees.append(Employee(
                name=str(name).lower().strip(),
                aliases=aliases_clean,
                min_salary=float(min_salary) if min_salary else 0.0,
                position=str(position).lower().strip() if position else "unknown",
            ))
        wb.close()
        return employees


class BaseReportParser(ABC):
    def __init__(self, tags: list[str]) -> None:
        self.tags = tags

    def can_handle(self, path: Path) -> bool:
        return matches_tags(path.name, self.tags)

    @abstractmethod
    def parse(self, path: Path) -> Any:
        pass


class DailyReportParser(BaseReportParser):
    def __init__(self) -> None:
        super().__init__([
            "наличка",
            "нал",
            "безнал",
        ])

    def parse(self, path: Path) -> DailyReport | None:
        wb = try_load_workbook(path, f"Закройте файл {path.stem} и повторите загрузку")
        if not wb:
            return None
        ws = wb.active

        staff = str(ws["B2"].value)
        doctor, admin = None, None
        if staff.count("/") == 1:
            doctor, admin = staff.strip().lower().split("/")
            doctor, admin = doctor.strip(), admin.strip()
        elif staff.count("\\") == 1:
            doctor, admin = staff.strip().lower().split("\\")
            doctor, admin = doctor.strip(), admin.strip()
        else:
            doctor = staff.strip().lower()

        doctor_salary = ws["R7"].value or 0.0
        admin_pharmacy_bonus = ws["R15"].value or 0.0

        wb.close()

        report_date = resolve_date(path.parent.name)
        if not report_date:
            logger.warning(f"Не удалось определить дату для файла {path.stem} из папки {path.parent.name}")

        cashless_tags = ["безнал"]
        cashless = matches_tags(path.name, cashless_tags)
        ultrasound_tags = ["узи"]
        ultrasound = matches_tags(path.name, ultrasound_tags)

        return DailyReport(
            path=path,
            date=report_date,
            doctor=doctor,
            admin=admin,
            doctor_salary=float(doctor_salary),
            admin_pharmacy_bonus=float(admin_pharmacy_bonus),
            cashless=cashless,
            ultrasound=ultrasound,
        )


class SalaryReportParser(BaseReportParser):
    def __init__(self) -> None:
        super().__init__(["итоги"])

    def parse(self, path: Path) -> SalaryReport | None:
        wb = try_load_workbook(path, f"Закройте файл {path.stem} и повторите загрузку")
        if not wb:
            return None
        ws = wb.active

        date_rows = [
            row[0].row
            for row in ws.iter_rows(min_col=1, max_col=1)
            if resolve_date(row[0].value) is not None
        ]
        last_row = max(date_rows) if date_rows else 2
        last_date = resolve_date(ws.cell(last_row, 1).value)

        wb.close()
        return SalaryReport(
            path=path,
            last_row=last_row,
            last_date=last_date,
        )


class ReportParserRegistry:
    def __init__(self) -> None:
        self.parsers: list[BaseReportParser] = [
            DailyReportParser(),
            SalaryReportParser(),
        ]

    def find_parser(self, path: Path) -> BaseReportParser | None:
        for parser in self.parsers:
            if parser.can_handle(path):
                logger.debug(f"Таблица {path.stem} отнесена к {parser.__class__.__name__}")
                return parser
        logger.warning(f"Таблица {path.stem} не распознана")
        return None
