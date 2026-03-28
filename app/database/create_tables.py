import logging
from sqlalchemy import text
try:
    from session import engine
    from models import Base
except ImportError:
    from database.session import engine
    from database.models import Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_db():
    """
    Creates all tables in the database and adds missing columns.
    """
    logger.info("Initializing database tables...")
    try:
        # Create tables that don't exist
        Base.metadata.create_all(bind=engine)
        
        # Add transcript column to youtube_videos if it doesn't exist
        with engine.begin() as conn:
            # Check if transcript column exists
            query = text("SELECT column_name FROM information_schema.columns WHERE table_name='youtube_videos' AND column_name='transcript'")
            result = conn.execute(query)
            if not result.fetchone():
                logger.info("Adding 'transcript' column to 'youtube_videos' table...")
                conn.execute(text("ALTER TABLE youtube_videos ADD COLUMN transcript TEXT"))
            
            # Add sent_at column to digest if it doesn't exist
            query = text("SELECT column_name FROM information_schema.columns WHERE table_name='digest' AND column_name='sent_at'")
            result = conn.execute(query)
            if not result.fetchone():
                logger.info("Adding 'sent_at' column to 'digest' table...")
                conn.execute(text("ALTER TABLE digest ADD COLUMN sent_at TIMESTAMP WITH TIME ZONE"))
        
        logger.info("Database initialization completed successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise e

if __name__ == "__main__":
    init_db()
