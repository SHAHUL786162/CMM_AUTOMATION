"""
utils.py
Common helper utilities for logging, timestamps, file checks, etc.
Universal design: safe across OS, disks, and network shares.
"""

import logging
import os
import time
import shutil
from datetime import datetime


# ----------------------------------------------------------------------
# LOGGING SETUP
# ----------------------------------------------------------------------

def get_logger(name: str, logfile: str = "logs/app.log", level: str = "INFO"):
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level.upper())
    os.makedirs(os.path.dirname(logfile), exist_ok=True)

    f_handler = logging.FileHandler(logfile, encoding="utf-8")
    f_handler.setLevel(level.upper())
    f_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] (%(filename)s:%(lineno)d) %(message)s"
    )
    f_handler.setFormatter(f_formatter)

    c_handler = logging.StreamHandler()
    c_handler.setLevel(level.upper())
    c_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    c_handler.setFormatter(c_formatter)

    logger.addHandler(f_handler)
    logger.addHandler(c_handler)
    logger.propagate = False

    return logger


# ----------------------------------------------------------------------
# TIMESTAMP UTILITIES
# ----------------------------------------------------------------------

def current_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def file_arrival_timestamp(filepath: str):
    try:
        ts = os.path.getctime(filepath)
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return current_timestamp()


# ----------------------------------------------------------------------
# FILE CHECK HELPERS
# ----------------------------------------------------------------------

def wait_until_file_copy_complete(filepath: str, logger=None, timeout=15):
    start = time.time()
    previous_size = -1

    if logger:
        logger.info(f"Waiting for file copy to complete: {os.path.basename(filepath)}")

    while True:
        try:
            current_size = os.path.getsize(filepath)
        except FileNotFoundError:
            return False

        if current_size == previous_size and current_size > 0:
            if logger:
                logger.info(f"File copy completed: {filepath}")
            return True

        previous_size = current_size
        time.sleep(0.4)

        if time.time() - start > timeout:
            if logger:
                logger.error(f"Timeout while waiting for file copy: {filepath}")
            return False


def ensure_folder(path: str):
    os.makedirs(path, exist_ok=True)


# ----------------------------------------------------------------------
# SAFETY UTILITIES (UNIVERSAL & ZERO-LOSS)
# ----------------------------------------------------------------------

def safe_delete(filepath: str, logger=None):
    try:
        os.remove(filepath)
        if logger:
            logger.info(f"Deleted file: {filepath}")
    except Exception as e:
        if logger:
            logger.error(f"Failed to delete file {filepath}: {e}")


def safe_copy_to_failed(src_path: str, failed_dir: str, logger=None):
    """
    Universal safe handling:
    COPY → VERIFY → DELETE
    Works across OS, disks, and network shares.
    """

    try:
        ensure_folder(failed_dir)

        filename = os.path.basename(src_path)
        dst_path = os.path.join(failed_dir, filename)

        # 1. Copy first
        shutil.copy2(src_path, dst_path)

        # 2. Verify copy
        if os.path.exists(dst_path) and os.path.getsize(dst_path) == os.path.getsize(src_path):
            os.remove(src_path)
            if logger:
                logger.error(f"Moved to failed folder safely: {filename}")
        else:
            if logger:
                logger.error(f"Verification failed while copying to failed: {filename}")

    except Exception as e:
        if logger:
            logger.exception(f"Failed to safely copy file to failed folder: {e}")

def minutes_since_creation(filepath: str) -> float:
    """
    Returns minutes since the file was first created (used for retry logic).
    """
    try:
        created = os.path.getctime(filepath)
        return (time.time() - created) / 60
    except Exception:
        return 0

