import smtplib
import logging
from email.message import EmailMessage
from typing import Optional

import config
from models.email import EmailContent

logger = logging.getLogger(__name__)

def send_email(email_content: EmailContent) -> bool:
    """
    Sends an email using the Gmail SMTP configuration.
    
    Args:
        email_content (EmailContent): The subject, body, and recipient of the email.
        
    Returns:
        bool: True if sent successfully, False otherwise.
    """
    if not config.SMTP_USERNAME or not config.SMTP_PASSWORD:
        logger.warning("SMTP credentials not set. Skipping email delivery.")
        return False

    # Create the email message
    msg = EmailMessage()
    msg.set_content(email_content.body)
    msg["Subject"] = email_content.subject
    msg["From"] = config.SMTP_USERNAME
    msg["To"] = email_content.recipient

    try:
        # Use SMTP_SSL for port 465
        logger.info(f"Connecting to SMTP server: {config.SMTP_SERVER}:{config.SMTP_PORT}")
        
        with smtplib.SMTP_SSL(config.SMTP_SERVER, config.SMTP_PORT) as server:
            logger.info(f"Logging in as: {config.SMTP_USERNAME}")
            server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            
            logger.info("Sending email...")
            server.send_message(msg)
            
        logger.info("Email sent successfully!")
        return True

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False
