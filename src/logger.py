from queue import Queue
from loguru import logger
from src.config import LOG_FILE


def app_filter(record: dict) -> bool:
    record["exception"] = None
    return True


def logger_init(log_queue: Queue) -> None:
    def queue_sink(message) -> None:
        record = message.record
        log_queue.put((record["level"].name, record["message"]))

    logger.remove()
    
    logger.add(
        sink=LOG_FILE,
        level="DEBUG",
        format="{time:HH:mm:ss.SS} {level} {message}",
        backtrace=True,
        diagnose=True,
        encoding="utf-8",
        rotation="5 MB",
    )

    logger.add(
        sink=queue_sink,
        level="INFO",
        format="{level} {message}",
        filter=app_filter,
    )
