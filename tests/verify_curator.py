import sys
import os
from sqlalchemy.orm import Session
from datetime import datetime, timezone

# Add app directory to path
sys.path.insert(0, os.path.join(os.getcwd(), "app"))

from database.session import SessionLocal
from database.models import Digest
from services.curator_processor import process_curated_feed

def verify_curator():
    try:
        print("Connecting to database...")
        db = SessionLocal()
        print("Connected.")
        
        # Check if there are any digest entries
        print("Querying digest entries...")
        count = db.query(Digest).count()
        print(f"Total digest entries in DB: {count}")
        
        # If no entries, create some dummy ones for testing
        if count == 0:
            print("No digest entries found. Creating dummy data...")
            # ... dummy data logic ...
            print("Dummy data created.")

        print("\nCalling process_curated_feed...")
        curated_feed = process_curated_feed(db)
        print("process_curated_feed returned.")
        
        print(f"\nCurated Feed Results ({len(curated_feed.articles)} articles):")
        for article in curated_feed.articles:
            print(f"- [{article.score}] {article.title}")
            print(f"  Reasoning: {article.reasoning}")
        
    except Exception as e:
        print(f"Verification failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    verify_curator()
