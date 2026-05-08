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
        self.geometry("600x600")
        self.title("CliNika")

        self.file_manager = file_manager
        self.table_registry = table_registry

        self.button1 = ctk.CTkButton(
            self,
            text="Найти файлы",
            command=self.find_files
        )
        self.button2 = ctk.CTkButton(
            self,
            text="Рассчитать",
            command=None
        )
        self.button3 = ctk.CTkButton(
            self,
            text="Заполнить таблицы",
            command=None
        )
        self.textbox = ctk.CTkTextbox(
            self,
            font=ctk.CTkFont(size=20)
        )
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
        self.textbox.insert("end", message)

    def find_files(self):
        self.file_manager.update_paths()
        self.table_registry.reset()

        for path in self.file_manager.get_file_paths():
            self.table_registry.add_table(path)
        self.table_registry.check_integrity()