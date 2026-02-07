"""
routes.py

Flask backend for:
- Viewing WhatsApp numbers
- Updating WhatsApp numbers
- Serving the UI (index.html)

This file is simple, easy to debug, and works on both
Laptop and Raspberry Pi hotspot networks.
"""

from flask import Flask, jsonify, request, send_from_directory
import os
from app.config_manager import ConfigManager
from app.utils import get_logger

# Find absolute paths so Flask can always locate index.html correctly
BASE_DIR = os.path.dirname(os.path.abspath(__file__))      # path/to/webui
ROOT_DIR = os.path.dirname(BASE_DIR)                       # path/to/project root

def create_app():
    app = Flask(__name__, static_folder=None)
    logger = get_logger("webui")

    cfg_mgr = ConfigManager(logger=logger)

    # --------------------------------------------------------------
    # Serve index.html (Web UI)
    # --------------------------------------------------------------
    @app.route("/")
    def index():
        return send_from_directory(os.path.join(ROOT_DIR, "webui"), "index.html")

    # --------------------------------------------------------------
    # API: Get the list of WhatsApp numbers
    # --------------------------------------------------------------
    @app.route("/numbers", methods=["GET"])
    def get_numbers():
        try:
            nums = cfg_mgr.get_numbers()
            return jsonify({"success": True, "numbers": nums})
        except Exception as e:
            logger.error(f"Failed to load numbers: {e}")
            return jsonify({"success": False, "error": "Unable to read numbers"}), 500

    # --------------------------------------------------------------
    # API: Update the list of WhatsApp numbers
    # --------------------------------------------------------------
    @app.route("/numbers", methods=["POST"])
    def update_numbers():
        try:
            data = request.json

            if not isinstance(data, dict) or "numbers" not in data:
                return jsonify({"success": False, "error": "Invalid format"}), 400

            nums = data["numbers"]

            if not isinstance(nums, list):
                return jsonify({"success": False, "error": "Numbers must be a list"}), 400

            # Save the numbers
            cfg_mgr.save_numbers(nums)
            logger.info("numbers.json updated through UI")

            return jsonify({"success": True})

        except Exception as e:
            logger.error(f"Failed to update numbers: {e}")
            return jsonify({"success": False, "error": "Update failed"}), 500

    return app
