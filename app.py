import customtkinter as ctk
from loguru import logger

from file_manager import FileManager
from table_registry import TableRegistry


class App(ctk.CTk):
    def __init__(
            self,
            file_manager: FileManager,
            table_registry: TableRegistry
    ):
        super().__init__()
        self.geometry("1280x600")
        self.title("CliNika")

        self.file_manager = file_manager
        self.table_registry = table_registry

        self.files_found = False
        self.calculation_complete = False

        self.button1 = ctk.CTkButton(
            self,
            text="Найти файлы",
            command=self.find_files
        )
        self.button2 = ctk.CTkButton(
            self,
            text="Рассчитать",
            command=self.calculate
        )
        self.button3 = ctk.CTkButton(
            self,
            text="Заполнить таблицы",
            command=self.fill_tables
        )
        self.textbox = ctk.CTkTextbox(
            self,
            font=ctk.CTkFont(size=20)
        )
        self.textbox.tag_config("INFO", foreground="white")
        self.textbox.tag_config("WARNING", foreground="gold")
        self.textbox.tag_config("ERROR", foreground="red")
        self.textbox.tag_config("CRITICAL", foreground="red")
        self.layout_elements()

    def layout_elements(self):
        self.button1.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.button2.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.button3.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        self.textbox.grid(row=0, column=1, rowspan=3, padx=10, pady=10, sticky="nsew")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

    def textbox_sink(self, message):
        record = message.record
        level = record["level"].name

        if not record["message"]:
            self.textbox.insert("end", "\n")
        else:
            self.textbox.insert(
                "end",
                f"{record['message']}\n",
                level,
            )

    def find_files(self):
        try:
            self.file_manager.update_paths()
            self.table_registry.reset()

            for path in self.file_manager.get_file_paths():
                self.table_registry.add_table(path)

            self.table_registry.is_valid()
            self.files_found = True

        except Exception:
            self.files_found = False
            logger.exception("Критическая ошибка, отправьте файл логов")
            raise

    def calculate(self):
        try:
            if not self.files_found:
                logger.error("Файлы не найдены, повторите предыдущий шаг")
                return
            if not self.table_registry.is_valid(silent=True):
                logger.error("Невозможно рассчитать")
                return
            if not self.table_registry.load_tables():
                logger.error("Невозможно рассчитать")
                return

            logger.info("")
            logger.info("Расчёт успешен")
            logger.info(
                f"Таблица заполнится датами с {self.table_registry.start_date():%d.%m.%Y} по "
                f"{self.table_registry.end_date():%d.%m.%Y}"
            )
            self.calculation_complete = True

        except Exception:
            self.calculation_complete = False
            logger.exception("Критическая ошибка, отправьте файл логов")
            raise

    def fill_tables(self):
        try:
            if not self.files_found:
                logger.error("Файлы не найдены, повторите предыдущий шаг")
                return
            if not self.calculation_complete:
                logger.error("Данные не рассчитаны, повторите предыдущий шаг")
                return
            self.table_registry.fill_tables()
        except Exception:
            logger.exception("Критическая ошибка, отправьте файл логов")
            raise