from typing import Callable

from loguru import logger
from pathlib import Path
from datetime import date

def logger_init(cwd: Path, textbox_sink: Callable):
    log_dir = cwd / "logs"
    log_dir.mkdir(exist_ok=True)

    logger.remove(0)
    logger.add(
        sink = log_dir / f"{date.today().strftime("%d.%m.%Y")}.log",
        level="DEBUG",
        format="{time:HH:mm:ss.SS} {level} {message}",
    )

    logger.add(
        sink=textbox_sink,
        level="INFO",
        format="{level} {message}",
    )
