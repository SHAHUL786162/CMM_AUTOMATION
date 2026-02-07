"""
email_api.py

Handles sending PDF files via SMTP email.
Recipients are loaded dynamically from numbers.json (via UI).
SMTP credentials are loaded from settings.json.
"""

import smtplib
from email.message import EmailMessage
import os


def send_email_with_pdf(
    filepath: str,
    subject: str,
    body_text: str,
    cfg_mgr,
    logger
) -> bool:
    """
    Sends an email with PDF attachment.

    Returns:
        True  -> email sent
        False -> failed
    """

    settings = cfg_mgr.get_settings()

    smtp_server = settings.get("SMTP_SERVER")
    smtp_port = int(settings.get("SMTP_PORT", 587))
    sender_email = settings.get("SENDER_EMAIL")
    app_password = settings.get("APP_PASSWORD")

    # ✅ Load recipients from UI-managed JSON
    receiver_emails = cfg_mgr.get_numbers()

    if not receiver_emails:
        logger.error("No recipient email IDs configured via UI")
        return False

    try:
        msg = EmailMessage()
        msg["From"] = sender_email
        msg["To"] = ", ".join(receiver_emails)
        msg["Subject"] = subject
        msg.set_content(body_text)

        with open(filepath, "rb") as f:
            pdf_data = f.read()

        msg.add_attachment(
            pdf_data,
            maintype="application",
            subtype="pdf",
            filename=os.path.basename(filepath)
        )

        logger.info("Connecting to SMTP server")

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(msg)
        server.quit()

        logger.info(f"Email sent successfully to {len(receiver_emails)} recipients")
        return True

    except Exception as e:
        logger.error(f"Email sending failed: {e}")
        return False
