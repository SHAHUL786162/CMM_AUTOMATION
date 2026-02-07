"""
file_watcher.py

Watches the incoming/ folder for new PDF files.
For each new file:
- Wait until copy is complete
- Capture timestamp
- Send to WhatsApp (via sender module)
- Delete after success
- Copy to failed/ and delete original after failure (filesystem-safe)

Universal design:
- Works on Windows, Linux, Raspberry Pi
- Works with local folders and network shares
- Zero PDF loss
"""

import os
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from app import utils
from app import sender


INCOMING_DIR = "data/incoming"
FAILED_DIR = "data/failed"


class PDFEventHandler(FileSystemEventHandler):
    """
    Watchdog handler triggered on file creation.
    """

    def __init__(self, stop_event, cfg_mgr, logger):
        super().__init__()
        self.stop_event = stop_event
        self.cfg_mgr = cfg_mgr
        self.logger = logger

        utils.ensure_folder(INCOMING_DIR)
        utils.ensure_folder(FAILED_DIR)

    def on_created(self, event):
        if event.is_directory:
            return

        filepath = event.src_path

        # Only handle PDF files
        if not filepath.lower().endswith(".pdf"):
            self.logger.info(f"Ignored non-PDF file: {filepath}")
            return

        filename = os.path.basename(filepath)
        self.logger.info(f"New file detected: {filename}")

        # Wait until file fully copied
        if not utils.wait_until_file_copy_complete(filepath, self.logger):
            self.logger.error(f"File copy incomplete or timeout: {filename}")
            utils.safe_copy_to_failed(filepath, FAILED_DIR, self.logger)
            return

        # Capture timestamp
        timestamp = utils.file_arrival_timestamp(filepath)
        self.logger.info(f"Arrival timestamp: {timestamp}")

        # Send file to WhatsApp
        success = sender.send_file(
            filepath=filepath,
            timestamp=timestamp,
            cfg_mgr=self.cfg_mgr,
            logger=self.logger
        )

        if success:
            utils.safe_delete(filepath, self.logger)
        else:
            utils.safe_copy_to_failed(filepath, FAILED_DIR, self.logger)


def start_watcher(stop_event, cfg_mgr):
    """
    Entry point called by main.py
    Runs the watchdog observer until stop_event is triggered.
    """

    logger = utils.get_logger("file-watcher")

    utils.ensure_folder(INCOMING_DIR)
    utils.ensure_folder(FAILED_DIR)

    event_handler = PDFEventHandler(stop_event, cfg_mgr, logger)
    observer = Observer()
    observer.schedule(event_handler, INCOMING_DIR, recursive=False)

    logger.info("File watcher started. Monitoring incoming PDFs...")
    observer.start()

    try:
        while not stop_event.is_set():
            time.sleep(60)  # run once per minute
            retry_failed_files(cfg_mgr, logger)

    except Exception as e:
        logger.exception(f"Watcher error: {e}")

    logger.info("Stopping file watcher...")
    observer.stop()
    observer.join()

def retry_failed_files(cfg_mgr, logger):
    utils.ensure_folder(FAILED_DIR)

    now = time.time()

    for filename in os.listdir(FAILED_DIR):
        if not filename.lower().endswith(".pdf"):
            continue

        filepath = os.path.join(FAILED_DIR, filename)

        age_minutes = utils.minutes_since_creation(filepath)

        # Decide retry interval
        if age_minutes < 60:
            retry_interval = 3      # first 1 hour
        elif age_minutes < 1440:
            retry_interval = 15     # next 23 hours
        else:
            retry_interval = 60     # after 1 day

        last_try = os.path.getmtime(filepath)
        minutes_since_last_try = (now - last_try) / 60

        if minutes_since_last_try < retry_interval:
            continue

        logger.info(
            f"Auto-retrying {filename} | age={int(age_minutes)} min | interval={retry_interval} min"
        )

        success = sender.send_file(
            filepath=filepath,
            timestamp=utils.file_arrival_timestamp(filepath),
            cfg_mgr=cfg_mgr,
            logger=logger,
            is_retry=True
        )

        if success:
            utils.safe_delete(filepath, logger)
            logger.info(f"Retry SUCCESS → deleted: {filename}")
        else:
            os.utime(filepath, None)  # update last retry time
            logger.warning(f"Retry FAILED → will retry later: {filename}")
