from collections import defaultdict
from datetime import date

from loguru import logger

from src.models import Employee, DailyReport, SalariesTable, SalariesRecord, Salary


class SalaryCalculator:
    def __init__(self, employees: list[Employee]) -> None:
        self.employees_by_name = {employee.name: employee for employee in employees}
        self.name_map = {alias: employee.name for employee in employees for alias in employee.aliases}
        for employee in employees:
            self.name_map[employee.name] = employee.name
        self.position_by_name = {employee.name: employee.position for employee in employees}

    def normalize_name(self, name: str | None) -> str | None:
        if not name:
            return None
        return self.name_map.get(name)

    def _is_owner(self, name: str) -> bool:
        pos = self.position_by_name.get(name)
        return pos.lower() == "owner" if pos else False

    def calculate(self, start_date: date, daily_reports: dict[date, list[DailyReport]]) -> SalariesTable | None:
        salaries_records: list[SalariesRecord] = []

        for reports_date, reports in daily_reports.items():
            if reports_date < start_date:
                continue
            salaries_total = defaultdict(float)
            salaries_cashless = defaultdict(float)

            for report in reports:
                doctor = self.normalize_name(report.doctor)
                admin = self.normalize_name(report.admin)

                if report.admin and not admin:
                    logger.error(f"Неизвестный администратор '{report.admin}' в {report.path.stem}")
                    return None

                if not doctor:
                    logger.error(
                        f"Ошибка при расчёте {report.path.stem}. Неизвестный доктор '{report.doctor}'.")
                    return None

                bonus_recipient = admin or doctor

                salaries_total[doctor] += report.doctor_salary
                salaries_total[bonus_recipient] += report.admin_pharmacy_bonus

                if report.cashless:
                    salaries_cashless[doctor] += report.doctor_salary
                    salaries_cashless[bonus_recipient] += report.admin_pharmacy_bonus

            salaries: list[Salary] = []
            for name, total_salary in salaries_total.items():
                min_salary = self.employees_by_name[name].min_salary
                match self.position_by_name[name]:
                    case "owner":
                        continue
                    case "doctor":
                        cashless_value = salaries_cashless[name]
                        cash_value = total_salary - cashless_value
                        if total_salary < min_salary:
                            cash_value += min_salary - total_salary
                    case "admin":
                        cashless_value = salaries_cashless[name]
                        cash_value = total_salary - cashless_value + min_salary
                    case _:
                        logger.error(f"{name} не имеет должности")
                        return None

                salaries.append(Salary(name, cash_value, cashless_value))

            salaries_records.append(SalariesRecord(reports_date, salaries))

        salaries_records.sort(key=lambda x: x.date)
        logger.info("Расчёт закончен")
        return SalariesTable(salaries_records)
