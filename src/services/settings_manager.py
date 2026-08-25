import json

from loguru import logger

from src.config import SETTINGS_FILE


class SettingsManager:
    @staticmethod
    def save_settings(settings: dict) -> None:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, ensure_ascii=False, indent=4)

    @staticmethod
    def load_settings() -> dict:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except (json.decoder.JSONDecodeError, FileNotFoundError):
            logger.info("Файл настроек пуст или отсутствует")
            return {}
