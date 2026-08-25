from queue import Queue
import customtkinter as ctk
from customtkinter import filedialog
from src.controller import Controller


class App(ctk.CTk):
    def __init__(self, log_queue: Queue, controller: Controller) -> None:
        super().__init__()
        self.log_queue = log_queue
        self.controller = controller
        self.accept_input = True

        self.find_files_button = ctk.CTkButton(
            self,
            text="Найти файлы",
            command=self.find_files,
            font=ctk.CTkFont(size=20)
        )
        self.load_files_button = ctk.CTkButton(
            self,
            text="Загрузить файлы",
            command=self.load_files,
            font=ctk.CTkFont(size=20)
        )
        self.calculate_button = ctk.CTkButton(
            self,
            text="Рассчитать",
            command=self.calculate,
            font=ctk.CTkFont(size=20)
        )
        self.fill_tables_button = ctk.CTkButton(
            self,
            text="Заполнить таблицы",
            command=self.fill_tables,
            font=ctk.CTkFont(size=20)
        )
        self.choose_folder_button = ctk.CTkButton(
            self,
            text="Выбрать папку",
            command=self.choose_folder,
            font=ctk.CTkFont(size=20)
        )
        self.textbox = ctk.CTkTextbox(
            self,
            font=ctk.CTkFont(size=20)
        )
        self.window_init()
        self.textbox_tag_config()
        self.layout_elements()
        self.poll_log_queue()

        self.controller.start_job("load_config", None)

    def window_init(self) -> None:
        self.geometry("1280x600")
        self.title("CliNika")

    def textbox_tag_config(self) -> None:
        self.textbox.tag_config("INFO", foreground="white")
        self.textbox.tag_config("WARNING", foreground="gold")
        self.textbox.tag_config("ERROR", foreground="red")
        self.textbox.tag_config("CRITICAL", foreground="red")

    def layout_elements(self) -> None:
        self.find_files_button.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.load_files_button.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.calculate_button.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        self.fill_tables_button.grid(row=3, column=0, padx=10, pady=10, sticky="nsew")
        self.choose_folder_button.grid(row=4, column=0, padx=10, pady=10, sticky="nsew")
        self.textbox.grid(row=0, column=1, rowspan=5, padx=10, pady=10, sticky="nsew")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=99)

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=1)

    def poll_log_queue(self) -> None:
        try:
            while not self.log_queue.empty():
                level, message = self.log_queue.get_nowait()
                if not message:
                    self.textbox.insert("end", "\n")
                else:
                    self.textbox.insert("end", f"{message}\n", level)
                self.textbox.see("end")
        finally:
            self.after(50, self.poll_log_queue)

    def enable_input(self) -> None:
        self.accept_input = True

    def choose_folder(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.controller.set_reports_dir(path)

    def find_files(self) -> None:
        if self.accept_input:
            self.accept_input = False
            self.controller.start_job("find_files", self.enable_input)

    def load_files(self) -> None:
        if self.accept_input:
            self.accept_input = False
            self.controller.start_job("load_files", self.enable_input)

    def calculate(self) -> None:
        if self.accept_input:
            self.accept_input = False
            self.controller.start_job("calculate", self.enable_input)

    def fill_tables(self) -> None:
        if self.accept_input:
            self.accept_input = False
            self.controller.start_job("fill_tables", self.enable_input)
