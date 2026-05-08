from pathlib import Path
from loguru import logger

from file_manager import FileManager
from table_registry import TableRegistry

from app import App

from logger import logger_init


cwd = Path.cwd()
file_manager = FileManager(cwd)
table_registry = TableRegistry()

app = App(file_manager, table_registry)

logger_init(cwd, app.textbox_sink)
logger.info("Startup")

app.mainloop()
