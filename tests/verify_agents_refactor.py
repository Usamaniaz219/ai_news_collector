import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'app')))

from agents.curator_agent import CuratorAgent
from agents.email_agent import EmailAgent
from models.user_profile import UserProfile
from models.curator import RankedArticle

def test_agents():
    # 1. Test CuratorAgent
    curator = CuratorAgent()
    user_profile = UserProfile(
        name="Test",
        email="test@example.com",
        interests=["AI", "Python"],
        background="Software Engineer",
        goals=["Learn about AI news"],
        expertise_level="Intermediate"
    )
    articles_data = [
        {
            "article_id": 1,
            "article_type": "anthropic",
            "title": "New AI Model",
            "category": "Technology",
            "summary": "This is a great model.",
            "url": "https://example.com/1"
        }
    ]
    
    print("Testing CuratorAgent...")
    feed = curator.rank_articles(user_profile, articles_data)
    print("Curator Agent Result:", feed.model_dump() if feed else "Failed")
    assert feed is not None
    assert len(feed.articles) == 1
    
    # 2. Test EmailAgent
    email_agent = EmailAgent()
    print("Testing EmailAgent...")
    email_content = email_agent.generate_email("Test", "test@example.com", feed.articles)
    print("Email Agent Result Subject:", email_content.subject)
    print("Email Agent Result Recipient:", email_content.recipient)
    assert email_content is not None

if __name__ == "__main__":
    try:
        import sys
        import os
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'app')))
        test_agents()
        print("Success! Both agents are working properly.")
    except Exception as e:
        print(f"Error testing agents: {e}")
        import traceback
        traceback.print_exc()
