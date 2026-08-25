from pathlib import Path
from typing import Callable, Literal
from threading import Thread
from loguru import logger

from src.loaders.file_scanner import FileScanner
from src.loaders.report_loader import ReportLoader
from src.loaders.report_parsers import StaffConfigParser
from src.models import Employee, Reports, SalariesTable
from src.services.salary_calculator import SalaryCalculator
from src.services.settings_manager import SettingsManager
from src.writers.salary_exporter import SalaryExporter

JobTypes = Literal[
    "load_config",
    "find_files",
    "load_files",
    "calculate",
    "fill_tables",
]


class Controller:
    def __init__(self) -> None:
        self.settings = {}
        self.employees: list[Employee] = []
        self.report_paths: list[Path] = []
        self.reports: Reports | None = None
        self.salaries_table: SalariesTable | None = None

    def set_reports_dir(self, path: str) -> None:
        self.settings["reports_dir"] = path
        settings_manager = SettingsManager()
        settings_manager.save_settings(self.settings)
        logger.info(f"Новая папка: {path}")

    def start_job(self, job_name: JobTypes, on_complete: Callable[[], None] | None = None) -> None:
        def worker() -> None:
            try:
                match job_name:
                    case "load_config":
                        logger.debug("Loading config")
                        settings_manager = SettingsManager()
                        self.settings = settings_manager.load_settings()
                        if self.settings.get("reports_dir"):
                            logger.info(f"Выбранная папка: {self.settings["reports_dir"]}")
                        staff_config_parser = StaffConfigParser()
                        self.employees = staff_config_parser.parse()
                    case "find_files":
                        if self.settings.get("reports_dir"):
                            logger.debug("Finding files")
                            file_scanner = FileScanner(Path(self.settings.get("reports_dir")))
                            file_scanner.update_paths()
                            self.report_paths = file_scanner.get_paths()
                        else:
                            logger.error("Выберете папку с таблицами")
                    case "load_files":
                        if self.report_paths:
                            logger.debug("Loading files")
                            report_loader = ReportLoader()
                            self.reports = report_loader.load_reports(self.report_paths)
                        else:
                            logger.error("Выполните предыдущий шаг")
                    case "calculate":
                        if self.reports and self.reports.salary_report:
                            logger.debug("Calculating salaries")
                            salary_calculator = SalaryCalculator(self.employees)
                            self.salaries_table = salary_calculator.calculate(
                                self.reports.salary_report.next_date,
                                self.reports.daily_reports
                            )
                        else:
                            logger.error("Выполните предыдущий шаг")
                    case "fill_tables":
                        if self.salaries_table and self.reports and self.reports.salary_report:
                            logger.debug("Filling tables")
                            salary_exporter = SalaryExporter()
                            salary_exporter.export_salaries(self.reports.salary_report, self.salaries_table)
                        else:
                            logger.error("Выполните предыдущий шаг")
            except Exception:
                logger.exception("Критическая ошибка, отправьте файл логов")
                raise
            finally:
                if on_complete:
                    on_complete()

        Thread(target=worker, daemon=True).start()
