from datetime import date, timedelta
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Employee:
    name: str
    aliases: list[str]
    min_salary: float
    position: str


@dataclass
class DailyReport:
    path: Path
    date: date
    doctor: str | None
    admin: str | None
    doctor_salary: float
    admin_pharmacy_bonus: float
    cashless: bool
    ultrasound: bool


@dataclass
class SalaryReport:
    path: Path
    last_row: int
    last_date: date | None

    @property
    def next_row(self) -> int:
        return self.last_row + 1

    @property
    def next_date(self) -> date:
        return self.last_date + timedelta(days=1) if self.last_date else None


@dataclass
class Reports:
    salary_report: SalaryReport
    daily_reports: dict[date, list[DailyReport]]


@dataclass
class Salary:
    employee: str
    cash: float
    cashless: float


@dataclass
class SalariesRecord:
    date: date
    salaries: list[Salary]


@dataclass
class SalariesTable:
    salaries_records: list[SalariesRecord]

    @property
    def last_date(self) -> date:
        return self.salaries_records[-1].date
