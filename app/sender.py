"""
sender.py

Handles:
- Validating PDF
- Sending PDF via Email (SMTP)
- Retry-aware email content
- Returning True / False to file_watcher

File deletion or moving to failed/ is handled by file_watcher.
"""

import os
from datetime import datetime
from app import utils
from app import email_api


def send_file(
    filepath: str,
    timestamp: str,
    cfg_mgr,
    logger,
    is_retry: bool = False
) -> bool:
    """
    Send a PDF file via Email.

    Args:
        filepath  : Full path of PDF
        timestamp : File arrival time
        is_retry  : Auto retry flag

    Returns:
        True  -> Success
        False -> Failure
    """

    filename = os.path.basename(filepath)

    # -----------------------------------------------------------
    # Validate file
    # -----------------------------------------------------------
    if not os.path.exists(filepath):
        logger.error(f"File not found: {filepath}")
        return False

    if not filename.lower().endswith(".pdf"):
        logger.error(f"Invalid file type: {filename}")
        return False

    # -----------------------------------------------------------
    # Prepare email content
    # -----------------------------------------------------------
    subject = "CMM Inspection Report"

    if is_retry:
        body = (
            "CMM Inspection Report (RETRY)\n\n"
            f"Original Received Time: {timestamp}\n"
            f"Resent Time: {utils.current_timestamp()}"
        )
    else:
        body = (
            "CMM Inspection Report\n\n"
            f"Received Time: {timestamp}"
        )

    logger.info("Sending PDF via Email")

    # -----------------------------------------------------------
    # Send Email
    # -----------------------------------------------------------
    success = email_api.send_email_with_pdf(
        filepath=filepath,
        subject=subject,
        body_text=body,
        cfg_mgr=cfg_mgr,
        logger=logger
    )

    if success:
        logger.info(f"SEND SUCCESS: {filename}")
        return True
    else:
        logger.error(f"SEND FAILED: {filename}")
        return False
