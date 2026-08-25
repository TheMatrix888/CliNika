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
        wb = try_load_workbook(STAFF_FILE, f"Закройте файл {STAFF_FILE.stem} и перезагрузите программу")
        if not wb:
            return None
        ws = wb.active
        employees : list[Employee] = []
        for name, aliases, min_salary, position in ws.iter_rows(2, max_col=4, values_only=True):
            employees.append(Employee(
                name.lower(),
                aliases.lower().strip().split(","),
                min_salary,
                position.lower(),
            ))
        wb.close()
        return employees


class BaseReportParser(ABC):
    def __init__(self, tags: list[str]) -> None:
        self.tags = tags

    def can_handle(self, path: Path) -> bool:
        return matches_tags(path.name, self.tags)

    @abstractmethod
    def parse(self, path: Path):
        ...


class DailyReportParser(BaseReportParser):
    def __init__(self):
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

        doctor_salary = ws["R7"].value
        admin_pharmacy_bonus = ws["R15"].value

        wb.close()

        report_date = resolve_date(path.parent.name)
        cashless_tags = ["безнал"]
        cashless = matches_tags(path.name, cashless_tags)
        ultrasound_tags = ["узи"]
        ultrasound = matches_tags(path.name, ultrasound_tags)
        return DailyReport(
            path,
            report_date,
            doctor,
            admin,
            doctor_salary,
            admin_pharmacy_bonus,
            cashless,
            ultrasound,
        )


class SalaryReportParser(BaseReportParser):
    def __init__(self):
        super().__init__([
            "итоги"
        ])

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
            path,
            last_row,
            last_date,
        )


class ReportParserRegistry:
    def __init__(self):
        self.parsers: list[BaseReportParser] = [
            DailyReportParser(),
            SalaryReportParser(),
        ]

    def find_parser(self, path: Path) -> BaseReportParser | None:
        for parser in self.parsers:
            if parser.can_handle(path):
                logger.debug(f"Table {path.stem} routed to {parser.__class__.__name__}")
                return parser
        logger.warning(f"Таблица {path.stem} не распознана")
        return None
