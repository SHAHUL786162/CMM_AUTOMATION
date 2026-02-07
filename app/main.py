#!/usr/bin/env python3
"""
app/main.py

Unified entry point for the CMM automation app.

Responsibilities:
- Configure logging
- Load configuration
- Start background file watcher
- Start Flask Web UI (optional)
- Handle graceful shutdown (SIGINT / SIGTERM)
- Provide simple CLI flags for debugging and selective start
"""

import argparse
import logging
import signal
import sys
import threading
import time
from typing import Optional

# Local imports (these modules will be created next)
try:
    from app import config_manager
    from app import utils
    from app import file_watcher
    # webui.routes should provide create_app() returning Flask app
    from webui.routes import create_app
except Exception as e:
    # We import lazily below to allow file-by-file generation.
    config_manager = None  # type: ignore
    utils = None  # type: ignore
    file_watcher = None  # type: ignore
    create_app = None  # type: ignore
    IMPORT_ERROR = e
else:
    IMPORT_ERROR = None  # type: ignore


def parse_args():
    p = argparse.ArgumentParser(description="CMM Automation - main launcher")
    p.add_argument("--debug", action="store_true", help="Run in debug mode (more verbose logs)")
    p.add_argument("--no-webui", action="store_true", help="Do not start the Web UI")
    p.add_argument("--watcher-only", action="store_true", help="Only run file watcher (no Web UI)")
    return p.parse_args()


def start_webui_thread(host: str, port: int, debug: bool, stop_event: threading.Event, logger: logging.Logger):
    """
    Start Flask web UI in a separate thread.
    We call create_app() from webui.routes which should return a Flask app.
    """
    if create_app is None:
        logger.error("Web UI create_app() not available. Skipping Web UI start.")
        return None

    app = create_app()
    # Run Flask dev server in a thread. In production a WSGI server is preferred.
    def run_flask():
        try:
            logger.info("Starting Web UI on %s:%d (debug=%s)", host, port, debug)
            # Using threaded=True so Flask handles multiple requests during demo
            app.run(host=host, port=port, debug=debug, threaded=True, use_reloader=False)
        except Exception as e:
            logger.exception("Web UI stopped with exception: %s", e)
        finally:
            stop_event.set()

    t = threading.Thread(target=run_flask, name="webui-thread", daemon=True)
    t.start()
    return t


def start_watcher_thread(stop_event: threading.Event, logger: logging.Logger, cfg_mgr):
    """
    Start the file watcher thread which monitors incoming PDFs.
    The file_watcher module should expose a start_watcher(stop_event, cfg_mgr) function.
    """
    if file_watcher is None:
        logger.error("file_watcher module not available. Cannot start watcher.")
        return None

    def run_watcher():
        try:
            logger.info("Starting file watcher.")
            # Expectation: file_watcher.start_watcher(stop_event, cfg_mgr, logger)
            # We'll call a function named `start_watcher` if available, else fallback to `run`
            if hasattr(file_watcher, "start_watcher"):
                file_watcher.start_watcher(stop_event, cfg_mgr)
            elif hasattr(file_watcher, "run"):
                file_watcher.run(stop_event, cfg_mgr)
            else:
                logger.error("file_watcher has no start_watcher/run function. Watcher will not run.")
                stop_event.set()
        except Exception:
            logger.exception("File watcher crashed unexpectedly.")
            stop_event.set()

    t = threading.Thread(target=run_watcher, name="watcher-thread", daemon=True)
    t.start()
    return t


def setup_signal_handlers(stop_event: threading.Event, logger: logging.Logger):
    def _handle(signum, frame):
        logger.info("Received signal %s, initiating graceful shutdown.", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, _handle)
    signal.signal(signal.SIGTERM, _handle)


def main():
    args = parse_args()

    # If import error occurred earlier, log it but allow the CLI to show message
    if IMPORT_ERROR is not None:
        print("Warning: Some modules could not be imported yet. You may be generating files file-by-file.")
        print("Import error:", IMPORT_ERROR)

    # Initialize a simple logger as early as possible (utils may not yet exist)
    # We'll use a basic fallback logger and later reconfigure if utils is available.
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s [%(levelname)s] (%(threadName)s) %(message)s",
    )
    logger = logging.getLogger("cmm-main")

    # If utils exists and provides get_logger, use it (consistent format)
    if utils is not None and hasattr(utils, "get_logger"):
        try:
            # utils.get_logger(name, logfile, level) is expected
            settings = None
            if config_manager is not None and hasattr(config_manager, "load_settings"):
                try:
                    settings = config_manager.load_settings()
                except Exception:
                    settings = None
            logfile = "logs/app.log"
            level = "DEBUG" if args.debug else settings.get("LOG_LEVEL", "INFO") if settings else ("DEBUG" if args.debug else "INFO")
            logger = utils.get_logger("cmm-main", logfile=logfile, level=level)
        except Exception:
            logger.exception("Failed to initialize structured logger from utils; using fallback logger.")

    logger.info("Starting CMM Automation application (debug=%s)", args.debug)

    # Initialize config manager
    cfg_mgr = None
    if config_manager is not None and hasattr(config_manager, "ConfigManager"):
        try:
            cfg_mgr = config_manager.ConfigManager()  # instance to manage numbers/settings
            logger.info("Configuration manager initialized.")
        except Exception:
            logger.exception("Failed to initialize configuration manager.")
    else:
        logger.warning("config_manager not available — running with limited functionality.")

    # Create stop event for graceful shutdown
    stop_event = threading.Event()
    setup_signal_handlers(stop_event, logger)

    # Start watcher unless explicitly disabled
    watcher_thread = None
    if not args.no_webui or args.watcher_only or not args.no_webui:
        # We'll start watcher unless user passed --no-webui and --watcher-only is False and they intended otherwise.
        # Simpler decision: start watcher unless they asked --no-webui and --watcher-only is False AND they actually wanted no watcher.
        watcher_thread = start_watcher_thread(stop_event, logger, cfg_mgr)

    # Start the web UI unless disabled or watcher-only mode
    webui_thread = None
    start_webui = True
    if args.no_webui:
        start_webui = False
    if args.watcher_only:
        start_webui = False

    if start_webui:
        # Determine host and port from settings if available
        host = "0.0.0.0"  # bind to all interfaces by default (so Pi hotspot client can access)
        port = 5000
        if cfg_mgr is not None and hasattr(cfg_mgr, "get_settings"):
            try:
                s = cfg_mgr.get_settings()
                host = s.get("WEBUI_HOST", host)
                port = int(s.get("WEBUI_PORT", port))
            except Exception:
                logger.exception("Failed to read webui host/port from settings; using defaults.")
        webui_thread = start_webui_thread(host, port, args.debug, stop_event, logger)

    # Main loop - wait for stop event
    try:
        while not stop_event.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received, shutting down.")
        stop_event.set()

    logger.info("Shutdown requested — waiting for threads to finish (brief wait).")
    # give threads a short time to finish work
    if watcher_thread is not None:
        watcher_thread.join(timeout=3.0)
    if webui_thread is not None:
        # If Flask server running in thread, we cannot reliably join; it will exit after stop_event set if implemented.
        webui_thread.join(timeout=1.0)

    logger.info("CMM Automation stopped cleanly.")
    sys.exit(0)


if __name__ == "__main__":
    main()
