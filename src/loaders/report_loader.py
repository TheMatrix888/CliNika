from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from time import time

from loguru import logger

from src.loaders.report_parsers import ReportParserRegistry, DailyReportParser, SalaryReportParser
from src.models import Reports, SalaryReport, DailyReport


class ReportLoader:
    @staticmethod
    def load_reports(paths: list[Path]) -> Reports | None:
        report_parser_registry = ReportParserRegistry()
        daily_reports: dict[date, list[DailyReport]] = defaultdict(list)
        cash, cashless, ultrasound = 0, 0, 0

        salary_report: SalaryReport | None = None

        start = time()

        for path in paths:
            parser = report_parser_registry.find_parser(path)
            if isinstance(parser, DailyReportParser):
                daily_report = parser.parse(path)
                if daily_report:
                    daily_reports[daily_report.date].append(daily_report)
                    if daily_report.cashless:
                        cashless += 1
                    else:
                        cash += 1
                    ultrasound += 1 if daily_report.ultrasound else 0
            elif isinstance(parser, SalaryReportParser):
                if salary_report:
                    logger.warning(f"Дубликат таблицы зарплат - {path}")
                    logger.warning(f"Оригинал - {salary_report.path}")
                else:
                    salary_report = parser.parse(path)

        last_daily_report_date = max(daily_reports.keys()) if daily_reports else None

        if not salary_report:
            logger.error("Не найдена таблица зарплат")
        if not daily_reports:
            logger.error("Не найдена ни одна ежедневная таблица")
        if salary_report and daily_reports:
            logger.info(f"Найдены все необходимые таблицы за {time() - start:.1f}с")
            logger.info(f"{cash} таблиц нал")
            logger.info(f"{cashless} таблиц безнал")
            logger.info(f"{ultrasound} таблиц узи")
            if salary_report.last_date < last_daily_report_date:
                logger.info(
                    f"Будут заполнены даты {salary_report.next_date.strftime('%d.%m.%Y')} - {last_daily_report_date.strftime('%d.%m.%Y')}")
                ReportLoader._check_missing_dates(daily_reports, salary_report.next_date, last_daily_report_date)
            else:
                logger.error("Даты уже заполнены")
                logger.error(f"Зарплаты {salary_report.last_date.strftime('%d.%m.%Y')}")
                logger.error(f"Ежедневные таблицы {last_daily_report_date.strftime('%d.%m.%Y')}")
                return
        return Reports(
            salary_report,
            daily_reports,
        )

    @staticmethod
    def _check_missing_dates(
            daily_reports: dict[date, list[DailyReport]],
            start_date: date,
            end_date: date
    ) -> None:
        current_date = start_date
        missing_dates = []

        while current_date <= end_date:
            if current_date not in daily_reports:
                missing_dates.append(current_date)
            current_date += timedelta(days=1)

        if missing_dates:
            str_dates = [missing_date.strftime("%d.%m.%Y") for missing_date in missing_dates]
            logger.error(f"Отсутствуют отчеты за даты: {', '.join(str_dates)}")
