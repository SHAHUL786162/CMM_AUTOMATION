"""
config_manager.py

Handles reading/writing configuration files:
- numbers.json  (Recipient EMAIL IDs)
- settings.json (Email / retry / UI settings)

This module is dependency-free, stable, and production-safe.
"""

import json
import os
from typing import List, Dict, Any
from app import utils


CONFIG_DIR = "config"
NUMBERS_FILE = os.path.join(CONFIG_DIR, "numbers.json")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")


class ConfigManager:
    def __init__(self, logger=None):
        self.logger = logger or utils.get_logger("config-manager")

        utils.ensure_folder(CONFIG_DIR)

        self._ensure_numbers_file()
        self._ensure_settings_file()

    # ----------------------------------------------------------------------
    # RECIPIENT EMAIL IDS (numbers.json)
    # ----------------------------------------------------------------------

    def _ensure_numbers_file(self):
        """Create numbers.json if missing or corrupted."""
        if not os.path.exists(NUMBERS_FILE):
            self.logger.info("Creating default numbers.json (email recipients).")
            self.save_numbers([])
            return

        try:
            with open(NUMBERS_FILE, "r", encoding="utf-8") as f:
                json.load(f)
        except Exception:
            self.logger.error("numbers.json corrupted. Resetting to empty list.")
            self.save_numbers([])

    def get_numbers(self) -> List[str]:
        """
        Returns list of recipient EMAIL IDs.
        (Variable name kept as 'numbers' for backward compatibility.)
        """
        try:
            with open(NUMBERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception as e:
            self.logger.error(f"Failed to read numbers.json: {e}")

        return []

    def save_numbers(self, numbers: List[str]):
        """Save recipient EMAIL IDs."""
        try:
            with open(NUMBERS_FILE, "w", encoding="utf-8") as f:
                json.dump(numbers, f, indent=4)
            self.logger.info("numbers.json updated (email recipients).")
        except Exception as e:
            self.logger.error(f"Failed to save numbers.json: {e}")

    # ----------------------------------------------------------------------
    # SETTINGS (settings.json)
    # ----------------------------------------------------------------------

    def _ensure_settings_file(self):
        """Create settings.json with defaults if missing/corrupt."""
        default_settings = {
            "RETRY_COUNT": 3,
            "WEBUI_HOST": "0.0.0.0",
            "WEBUI_PORT": 5000,

            # Email settings (SMTP)
            "SMTP_SERVER": "smtp.gmail.com",
            "SMTP_PORT": 587,
            "SENDER_EMAIL": "",
            "APP_PASSWORD": ""
        }

        if not os.path.exists(SETTINGS_FILE):
            self.logger.info("Creating default settings.json.")
            self.save_settings(default_settings)
            return

        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                json.load(f)
        except Exception:
            self.logger.error("settings.json corrupted. Resetting to defaults.")
            self.save_settings(default_settings)

    def get_settings(self) -> Dict[str, Any]:
        """Return settings dictionary."""
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Failed to load settings.json: {e}")
            return {}

    def save_settings(self, settings: Dict[str, Any]):
        """Save settings dictionary."""
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4)
            self.logger.info("settings.json updated.")
        except Exception as e:
            self.logger.error(f"Failed to save settings.json: {e}")
