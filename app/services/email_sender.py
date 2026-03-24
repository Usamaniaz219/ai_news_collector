import smtplib
import logging
import markdown
from email.message import EmailMessage
from typing import Optional

import config
from models.email import EmailContent

logger = logging.getLogger(__name__)

def _get_html_template(body_html: str) -> str:
    """
    Wraps the HTML content in a beautiful CSS template.
    """
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f4f7f6;
            }}
            .container {{
                background-color: #ffffff;
                padding: 30px;
                border-radius: 12px;
                box-shadow: 0 4px 10px rgba(0,0,0,0.05);
            }}
            h1 {{
                color: #2c3e50;
                font-size: 24px;
                margin-top: 0;
            }}
            h2 {{
                color: #3498db;
                border-bottom: 2px solid #ecf0f1;
                padding-bottom: 10px;
                margin-top: 30px;
                font-size: 20px;
            }}
            h3 {{
                color: #2c3e50;
                margin-top: 25px;
                margin-bottom: 10px;
                font-size: 18px;
            }}
            p {{
                margin: 10px 0;
            }}
            a {{
                display: inline-block;
                margin-top: 10px;
                color: #ffffff !important;
                background-color: #3498db;
                padding: 10px 20px;
                text-decoration: none;
                border-radius: 5px;
                font-weight: bold;
            }}
            a:hover {{
                background-color: #2980b9;
            }}
            hr {{
                border: 0;
                border-top: 1px solid #ecf0f1;
                margin: 25px 0;
            }}
            .footer {{
                margin-top: 30px;
                font-size: 12px;
                color: #7f8c8d;
                text-align: center;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            {body_html}
            <div class="footer">
                Sent with love from your AI News Collector
            </div>
        </div>
    </body>
    </html>
    """

def send_email(email_content: EmailContent) -> bool:
    """
    Sends a beautiful HTML email (with plain text fallback) using Gmail SMTP.
    """
    if not config.SMTP_USERNAME or not config.SMTP_PASSWORD:
        logger.warning("SMTP credentials not set. Skipping email delivery.")
        return False

    # 1. Convert Markdown to HTML
    body_html_content = markdown.markdown(email_content.body)
    full_html = _get_html_template(body_html_content)

    # 2. Create Multipart Email
    msg = EmailMessage()
    msg["Subject"] = email_content.subject
    msg["From"] = config.SMTP_USERNAME
    msg["To"] = email_content.recipient
    
    # Set plain text as fallback
    msg.set_content(email_content.body)
    
    # Add HTML version
    msg.add_alternative(full_html, subtype="html")

    try:
        logger.info(f"Connecting to SMTP server: {config.SMTP_SERVER}:{config.SMTP_PORT}")
        
        with smtplib.SMTP_SSL(config.SMTP_SERVER, config.SMTP_PORT) as server:
            logger.info(f"Logging in as: {config.SMTP_USERNAME}")
            server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            
            logger.info("Sending beautiful HTML email...")
            server.send_message(msg)
            
        logger.info("Email sent successfully!")
        return True

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False
