from abc import abstractmethod, ABC
from copy import copy
from datetime import datetime, date
from pathlib import Path
import re
from loguru import logger
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def resolve_date(value) -> datetime | None:
    if isinstance(value, datetime) or isinstance(value, date):
        return value
    match = re.search(r"\d{2}\.\d{2}\.\d{4}", value)
    if match:
        return datetime.strptime(match.group(), "%d.%m.%Y")

    match = re.search(r"\d{2}\.\d{2}\.\d{2}", value)
    if match:
        return datetime.strptime(match.group(), "%d.%m.%y")

    return None


def format_date(value):
    return value.strftime("%d.%m.%Y") if value else "не определена"


STAFF_MAP = {
    "рябчук": "Вячеслав",
    "вячеслав": "Вячеслав",
    "данилова": "Оля",
    "оля": "Оля",
    "ольга": "Оля",
    "маркиянчик": "Таня",
    "таня": "Таня",
    "татьяна": "Таня",
    "томилова": "Элла",
    "элла": "Элла",
    "бабенкова": "Анна",
    "анна": "Анна",
    "аня": "Анна",
}

STAFF_COLUMNS_MAP = {
    "Вячеслав": (2, 3),  # B (нал), C (бн)
    "Оля": (4, 5),  # D (нал), E (бн)
    "Таня": (6, 7),  # F (нал), G (бн)  (Маркиянчик)
    "Элла": (8, 9),  # H (нал), I (бн)  (Томилова)
    "Анна": (10, 11),  # J (нал), K (бн)  (Бабенкова)
}


def normalize_person(raw_name: str | None) -> str | None:
    if not raw_name:
        return None
    name = str(raw_name).lower().strip()
    if "хижа" in name:
        return None
    for staff_name, normalized_name in STAFF_MAP.items():
        if staff_name in name:
            return normalized_name
    return None


class Table(ABC):
    def __init__(self, path: Path):
        self.path = path

    @abstractmethod
    def load(self):
        ...

    @abstractmethod
    def is_valid(self):
        ...


class DailyTable(Table):
    unique = False
    date = None  # resulting, overall date
    date_from_folder = None
    date_from_filename = None
    date_from_file = None
    doctor = None
    admin = None
    doctor_salary = None
    admin_salary = None

    def _check_dates(self):
        message = None
        dates = {
            self.date_from_folder,
            self.date_from_filename,
            self.date_from_file
        }

        if len(dates) != 1:
            message = "\n".join(["Несоответствие дат файла:",
                                 f"Папка {format_date(self.date_from_folder)}",
                                 f"Имя файла {format_date(self.date_from_filename)}",
                                 f"Внутри файла {format_date(self.date_from_file)}",
                                 f"По умолчанию выбрана дата папки {format_date(self.date_from_folder)}"
                                 ])
        self.date = self.date_from_folder

        return "warning", message

    def _check_staff(self):
        message = None
        message_type = None
        if self.doctor:
            if not self.admin:
                message_type = "info"
                message = f"Администратор не найден, его работу выполнял доктор {self.doctor}"
                if "хижа" not in self.doctor.lower():
                    self.admin = self.doctor
        else:
            message_type = "error"
            if self.admin:
                message = "Доктор не найден"
            else:
                message = "Доктор и администратор не найдены"
        return message_type, message

    def _check_salaries(self):
        message = ""
        if (self.doctor == self.admin) and self.doctor and "хижа" not in self.doctor.lower():
            message_type = "info"
            message = f"К ЗП доктора прибавляется ЗП Администратора = {self.admin_salary}"
            self.doctor_salary += self.admin_salary
        else:
            message_type = "warning"
            if not self.doctor_salary:
                message += "ЗП доктора не найдена, по умолчанию = 0"
            if not self.admin_salary:
                message += "ЗП администратора не найдена, по умолчанию = 0"
        return message_type, message

    validation_checks = [
        _check_dates,
        _check_staff,
        _check_salaries,
    ]

    def __init__(self, path: Path):
        super().__init__(path)
        self.date_from_folder = resolve_date(self.path.parent.name)
        self.date_from_filename = resolve_date(self.path.stem)

    def load(self):
        workbook = load_workbook(self.path, data_only=True)
        worksheet = workbook.active

        self.date_from_file = resolve_date(worksheet["A2"].value)

        staff = str(worksheet["B2"].value or "").strip()
        if "\\" in staff:
            parts = staff.split("\\")
            self.doctor = parts[0].strip() if parts[0].strip() else None
            self.admin = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
        elif "/" in staff:
            parts = staff.split("/")
            self.doctor = parts[0].strip() if parts[0].strip() else None
            self.admin = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
        else:
            self.doctor = staff if staff else None
            self.admin = None

        self.doctor_salary = float(worksheet["R7"].value or 0)
        self.admin_salary = float(worksheet["R13"].value or 0)
        self.admin_pharmacy_bonus = float(worksheet["R15"].value or 0)
        workbook.close()

    def is_valid(self) -> bool:
        errors = []

        for check in self.validation_checks:
            message_type, message = check(self)
            if message:
                errors.append((message_type, message))

        if errors:
            logger.info("")
            logger.info(f"В таблице {self.path.name}")
            for error in errors:
                if error[0] == "info":
                    logger.info(error[1])
                elif error[0] == "warning":
                    logger.warning(error[1])
                elif error[0] == "error":
                    logger.error(error[1])

        return not any(level == "error" for level, _ in errors)


class DailyTableUS(DailyTable):
    ...


class DailyCash(DailyTable):
    ...


class DailyCashUS(DailyTable):
    ...


class DailyCashless(DailyTable):
    ...


class DailyCashlessUS(DailyTable):
    ...


class UniqueTable(Table, ABC):
    unique = True
    last_date = None
    workbook = None

    def open(self):
        self.workbook = load_workbook(self.path)

    def save(self):
        if self.workbook:
            self.workbook.save(self.path)

    def close(self):
        if self.workbook:
            self.workbook.close()
            self.workbook = None


class CurrentAccount(UniqueTable):
    # TODO
    def is_valid(self) -> bool:
        return True

    def load(self):
        pass


class Salaries(UniqueTable):
    staff = None

    def __init__(self, path: Path):
        super().__init__(path)
        self._column_templates = {}

    def _get_template_styles(self, worksheet):
        if self._column_templates:
            return self._column_templates

        templates = {}
        for col in range(1, 16):
            for r in range(worksheet.max_row, 0, -1):
                c = worksheet.cell(row=r, column=col)
                if c.value is not None and c.has_style and c.style_id != 0:
                    templates[col] = c
                    break
        self._column_templates = templates
        return templates

    @staticmethod
    def _apply_style(src_cell, dst_cell):
        if src_cell and src_cell.has_style:
            dst_cell.font = copy(src_cell.font)
            dst_cell.fill = copy(src_cell.fill)
            dst_cell.border = copy(src_cell.border)
            dst_cell.alignment = copy(src_cell.alignment)
            dst_cell.number_format = src_cell.number_format

    def load(self):
        workbook = load_workbook(self.path, data_only=True)
        worksheet = workbook.active
        date_rows = [
            cell.row
            for cell in worksheet["A"]
            if cell.value is not None and resolve_date(cell.value) is not None
        ]
        last_row = max(date_rows) if date_rows else 2
        self.last_date = resolve_date(worksheet.cell(last_row, 1).value)
        self.staff = [
            cell.value
            for cell in worksheet[1]
            if cell.value is not None
        ]
        workbook.close()

    def is_valid(self) -> bool:
        checks = {
            "last_date": ("error", "Не найдена последняя дата"),
            "staff": ("error", "Не найдены сотрудники")
        }

        errors = []

        for field, message in checks.items():
            if not getattr(self, field):
                errors.append(message)

        if errors:
            logger.info(f"В таблице по пути {self.path}")
            for error in errors:
                logger.error(f"{error[1]}")

        return not errors

    def add_record(self, record_date: datetime | date, staff_salaries: dict):
        if not self.workbook:
            self.open()

        worksheet = self.workbook.active
        templates = self._get_template_styles(worksheet)

        date_rows = [
            cell.row
            for cell in worksheet["A"]
            if cell.value is not None and resolve_date(cell.value) is not None
        ]
        next_row = max(date_rows) + 1 if date_rows else 3

        datetime_value = (
            datetime(record_date.year, record_date.month, record_date.day, 0, 0)
            if isinstance(record_date, date) and not isinstance(record_date, datetime)
            else record_date
        )

        date_coord = f"{get_column_letter(1)}{next_row}"
        worksheet[date_coord] = datetime_value.date()
        self._apply_style(templates.get(1), worksheet[date_coord])

        for person, (cash_column, cashless_column) in STAFF_COLUMNS_MAP.items():
            salary = staff_salaries.get(person, {})
            cash_value = salary.get("cash")
            cashless_value = salary.get("cashless")

            if cash_value is not None and cash_value > 0:
                cash_coord = f"{get_column_letter(cash_column)}{next_row}"
                worksheet[cash_coord] = round(cash_value, 2)
                self._apply_style(templates.get(cash_column), worksheet[cash_coord])

            if cashless_value is not None and cashless_value > 0:
                cashless_coord = f"{get_column_letter(cashless_column)}{next_row}"
                worksheet[cashless_coord] = round(cashless_value, 2)
                self._apply_style(templates.get(cashless_column), worksheet[cashless_coord])

        self.last_date = datetime_value


class FeedStock(UniqueTable):
    # TODO
    def is_valid(self) -> bool:
        return True

    def load(self):
        pass


class MedicineStock(UniqueTable):
    # TODO
    def is_valid(self) -> bool:
        return True

    def load(self):
        pass
