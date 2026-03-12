import requests
import re
import logging
import datetime
from typing import Optional, List
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled, 
    NoTranscriptFound, 
    VideoUnavailable, 
    InvalidVideoId
)

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import requests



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
    transcript: Optional[str] = None
    duration_seconds: Optional[int] = None
    is_live: bool = False
    is_vod: bool = False
    published_at: Optional[datetime] = None  # Added published_at to the model for convenience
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

    def get_videos(self, channel_id: str, start_time: datetime, end_time: datetime) -> List[ChannelVideo]:
        """
        Fetches videos from a channel's RSS feed within a specified timeframe.

        Args:
            channel_id (str): The YouTube channel ID.
            start_time (datetime): Start datetime (inclusive).
            end_time (datetime): End datetime (inclusive).

        Returns:
            List[ChannelVideo]: List of videos found in the timeframe.
        """

        # Ensure start_time and end_time are timezone-aware
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=timezone.utc)
        if end_time.tzinfo is None:
            end_time = end_time.replace(tzinfo=timezone.utc)

        rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
        videos: List[ChannelVideo] = []

        try:
            response = requests.get(rss_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            
            root = ET.fromstring(response.content)
            # Atom namespace
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            
            for entry in root.findall('atom:entry', ns):
                title_elem = entry.find('atom:title', ns)
                link_elem = entry.find('atom:link', ns)
                id_elem = entry.find('atom:id', ns)
                published_elem = entry.find('atom:published', ns)

                if any(elem is None for elem in [title_elem, link_elem, id_elem, published_elem]):
                    continue

                title = title_elem.text
                link = link_elem.attrib['href']
                video_id = id_elem.text.split(':')[-1]
                published_text = published_elem.text
                published_at = datetime.fromisoformat(published_text.replace('Z', '+00:00'))

                if start_time <= published_at <= end_time:
                    logger.info(f"Processing video: {video_id}")
                    # Fetch full metadata
                    video_metadata = self.get_video_metadata(video_id)
                    video_metadata.published_at = published_at
                    
                    # Fetch transcript
                    transcript_obj = self.get_transcript(video_id)
                    # If transcript has error message, set to None as per requirements
                    if transcript_obj.text.startswith("[Error:"):
                        video_metadata.transcript = None
                    else:
                        video_metadata.transcript = transcript_obj.text
                    
                    videos.append(video_metadata)
        except Exception as e:
            logger.error(f"Error fetching RSS for channel {channel_id}: {e}")

        return videos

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

            # Extract Description - more robust extraction from ytInitialData if meta tag fails
            description = ""
            description_match = re.search(r'<meta name="description" content="([^"]+)">', html)
            if description_match:
                description = description_match.group(1)
            else:
                # Fallback to searching in ytInitialData JSON structure within HTML
                desc_pattern = r'"shortDescription":"(.*?)"'
                desc_match = re.search(desc_pattern, html, re.DOTALL)
                if desc_match:
                    description = desc_match.group(1).replace('\\n', '\n').replace('\\"', '"')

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
