import logging
from sqlalchemy.orm import Session

from models.email import EmailContent
from agents.email_agent import EmailAgent
from services.curator_processor import process_curated_feed, load_user_profile

logger = logging.getLogger(__name__)

def generate_email(db: Session) -> EmailContent:
    """
    Orchestrates the email generation process:
    1. Loads user profile.
    2. Gets curated feed.
    3. Uses EmailAgent to build the email.
    """
    logger.info("Starting email generation process.")
    
    # 1. Load User Profile
    try:
        user_profile = load_user_profile()
    except Exception as e:
        logger.error(f"Failed to load user profile: {e}")
        raise
        
    # 2. Get Curated Feed
    # We use the existing process_curated_feed which returns top 10 articles.
    # The EmailAgent will pick the top 5.
    curated_feed = process_curated_feed(db)
    
    if not curated_feed.articles:
        logger.warning("No curated articles found for the email.")
        return EmailContent(
            subject="Daily AI Digest - No updates today",
            body=f"Hey {user_profile.name},\n\nNo new AI articles matched your interests in the last 24 hours. Check back tomorrow!",
            recipient=user_profile.email
        )
        
    # 3. Generate Email with EmailAgent
    email_agent = EmailAgent()
    
    # We take the top articles that will be in the email (EmailAgent picks top 5 usually)
    # But for safety, we'll track all top 10 from the curated feed that the agent considers
    # Actually, EmailAgent.generate_email signature takes curated_feed.articles
    # Let's see what EmailAgent does. For now, we'll mark the top 10 as sent if they are passed to the agent.
    # If the user wants only the 5 actually in the body, we'd need to change EmailAgent too.
    # Most likely, we want to mark all 10 as "shown" or "sent" so they don't appear tomorrow.
    
    article_ids = [a.article_id for a in curated_feed.articles]
    
    email_content = email_agent.generate_email(user_profile.name, user_profile.email, curated_feed.articles)
    email_content.article_ids = article_ids
    
    logger.info(f"Email content generated successfully with {len(article_ids)} articles.")
    return email_content
