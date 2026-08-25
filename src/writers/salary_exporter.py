from loguru import logger
from openpyxl.reader.excel import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from src.models import SalariesTable, SalaryReport
from src.writers.excel_tools import write_cell


def _get_employees_columns_mapping(ws: Worksheet) -> dict[str, int]:
    mapping = {}
    for col in ws.iter_cols(min_col=2, min_row=1, max_row=1):
        cell = col[0]
        if cell.value is not None:
            mapping[str(cell.value).lower()] = cell.column
    return mapping


class SalaryExporter:
    @staticmethod
    def export_salaries(salary_report: SalaryReport, salaries_table: SalariesTable):
        try:
            wb = load_workbook(salary_report.path)
        except PermissionError:
            logger.error(f"Закройте файл {salary_report.path.stem} и повторите действие")
            return None

        ws = wb.active
        employees_mapping = _get_employees_columns_mapping(ws)

        start_row = salary_report.next_row
        for i, record in enumerate(salaries_table.salaries_records):
            current_row = start_row + i

            write_cell(ws, current_row, 1, record.date)

            for employee, col in employees_mapping.items():
                for salary in record.salaries:
                    if salary.employee == employee:
                        write_cell(ws, current_row, col, salary.cash)
                        write_cell(ws, current_row, col + 1, salary.cashless)
        wb.save(salary_report.path)
        logger.info("Таблицы заполнены!")
        return None
