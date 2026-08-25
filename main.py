from queue import Queue
from loguru import logger

from src.app import App
from src.controller import Controller
from src.logger import logger_init


def main():
    log_queue = Queue()
    logger_init(log_queue)

    controller = Controller()
    app = App(log_queue, controller)

    logger.info("Startup")

    app.mainloop()


if __name__ == "__main__":
    main()
