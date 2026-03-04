import requests
import re
import logging
from typing import Optional, List
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled, 
    NoTranscriptFound, 
    VideoUnavailable, 
    InvalidVideoId
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChannelVideo(BaseModel):
    """
    Represents a YouTube channel video with its metadata.
    """
    video_id: str
    title: str
    description: Optional[str] = None
    duration_seconds: Optional[int] = None
    is_live: bool = False
    is_vod: bool = False
    url: str
    error: Optional[str] = None

class Transcript(BaseModel):
    """
    Represents the full transcript text of a YouTube video.
    """
    text: str

class YouTubeScraper:
    """
    A utility class for scraping YouTube video metadata and transcripts
    without using the official YouTube Data API.
    """

    def __init__(self, timeout: int = 10):
        """
        Initializes the YouTubeScraper.

        Args:
            timeout (int): Timeout for HTTP requests in seconds.
        """
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def get_video_metadata(self, video_id: str) -> ChannelVideo:
        """
        Extracts video metadata including title, description, and status.

        Args:
            video_id (str): The 11-character YouTube video ID.

        Returns:
            ChannelVideo: A Pydantic model containing video metadata.
        """
        url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            html = response.text

            # Extract Title
            title_match = re.search(r'<meta name="title" content="([^"]+)">', html)
            title = title_match.group(1) if title_match else "Unknown Title"

            # Extract Description
            description_match = re.search(r'<meta name="description" content="([^"]+)">', html)
            description = description_match.group(1) if description_match else ""

            # Check if Live or VOD (Past Livestream)
            is_live = '"isLive":true' in html
            is_vod = '"isLiveContent":true' in html and not is_live

            # Extract Duration (if available in ytInitialData)
            duration_match = re.search(r'"approxDurationMs":"(\d+)"', html)
            duration_seconds = int(duration_match.group(1)) // 1000 if duration_match else None

            return ChannelVideo(
                video_id=video_id,
                title=title,
                description=description,
                duration_seconds=duration_seconds,
                is_live=is_live,
                is_vod=is_vod,
                url=url
            )

        except requests.RequestException as e:
            logger.error(f"Error fetching metadata for {video_id}: {e}")
            return ChannelVideo(
                video_id=video_id,
                title="Error",
                url=url,
                error=f"Request failed: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unexpected error parsing metadata for {video_id}: {e}")
            return ChannelVideo(
                video_id=video_id,
                title="Error",
                url=url,
                error=f"Parsing failed: {str(e)}"
            )

    def get_transcript(self, video_id: str, languages: List[str] = ['en']) -> Transcript:
        """
        Retrieves the transcript of a video.

        Args:
            video_id (str): The YouTube video ID.
            languages (List[str]): List of language codes to try.

        Returns:
            Transcript: A Pydantic model containing the transcript text.
        """
        try:
            api = YouTubeTranscriptApi()
            transcript_list = api.list(video_id)
            
            # Try to find a manual or generated transcript in the requested languages
            try:
                transcript = transcript_list.find_transcript(languages)
            except NoTranscriptFound:
                # Fallback to generated if manual not found
                transcript = transcript_list.find_generated_transcript(languages)
            
            data = transcript.fetch()
            text = " ".join([item['text'] for item in data])
            return Transcript(text=text)

        except (TranscriptsDisabled, NoTranscriptFound):
            logger.warning(f"Transcripts are disabled or not found for video: {video_id}")
            return Transcript(text="[Error: Transcripts are disabled or not available for this video.]")
        except (VideoUnavailable, InvalidVideoId):
            logger.error(f"Video unavailable or invalid ID: {video_id}")
            return Transcript(text=f"[Error: Video {video_id} is unavailable or the ID is invalid.]")
        except Exception as e:
            logger.error(f"Unexpected error retrieving transcript for {video_id}: {e}")
            return Transcript(text=f"[Error: An unexpected error occurred: {str(e)}]")

    def get_vod_info(self, video_id: str) -> ChannelVideo:
        """
        Specific helper to check VOD status and metadata.

        Args:
            video_id (str): The YouTube video ID.

        Returns:
            ChannelVideo: A Pydantic model containing video metadata.
        """
        return self.get_video_metadata(video_id)


if __name__ == "__main__":
    scraper = YouTubeScraper()
    video_id = "dQw4w9WgXcQ"
    metadata = scraper.get_video_metadata(video_id)
    print(metadata)
    transcript:Transcript = scraper.get_transcript(video_id)
    print(transcript.text)
