import unittest
from unittest.mock import patch, MagicMock
from models.email import EmailContent
from services.email_sender import send_email
import config

class TestEmailSender(unittest.TestCase):
    @patch('smtplib.SMTP_SSL')
    def test_send_email_success(self, mock_smtp):
        # Setup mock
        instance = mock_smtp.return_value.__enter__.return_value
        
        # Configure mock config
        config.SMTP_USERNAME = "test@gmail.com"
        config.SMTP_PASSWORD = "password"
        config.SMTP_SERVER = "smtp.gmail.com"
        config.SMTP_PORT = 465
        
        email_content = EmailContent(
            subject="Test Subject",
            body="# Test Header\n\nTest Body",
            recipient="recipient@example.com"
        )
        
        # Execute
        result = send_email(email_content)
        
        # Assert
        self.assertTrue(result)
        instance.login.assert_called_with("test@gmail.com", "password")
        
        # Verify send_message was called with a message containing HTML
        sent_msg = instance.send_message.call_args[0][0]
        self.assertEqual(sent_msg["Subject"], "Test Subject")
        
        # Check if alternative (HTML) was added
        has_html = any(part.get_content_type() == 'text/html' for part in sent_msg.iter_parts())
        self.assertTrue(has_html)

    @patch('smtplib.SMTP_SSL')
    def test_send_email_failure(self, mock_smtp):
        # Setup mock to raise exception
        mock_smtp.side_effect = Exception("SMTP connection failed")
        
        config.SMTP_USERNAME = "test@gmail.com"
        config.SMTP_PASSWORD = "password"
        
        email_content = EmailContent(
            subject="Test Subject",
            body="Test Body",
            recipient="recipient@example.com"
        )
        
        # Execute
        result = send_email(email_content)
        
        # Assert
        self.assertFalse(result)

    def test_send_email_missing_credentials(self):
        # Setup config with missing credentials
        config.SMTP_USERNAME = ""
        config.SMTP_PASSWORD = ""
        
        email_content = EmailContent(
            subject="Test Subject",
            body="Test Body",
            recipient="recipient@example.com"
        )
        
        # Execute
        result = send_email(email_content)
        
        # Assert
        self.assertFalse(result)

if __name__ == '__main__':
    unittest.main()
