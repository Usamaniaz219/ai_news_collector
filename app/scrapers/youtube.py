import requests
import feedparser
from datetime import datetime, timezone, timedelta
import re
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (TranscriptsDisabled, NoTranscriptFound)
from youtube_transcript_api.formatters import TextFormatter

def extract_channel_id_from_url(url: str) -> str:
    """
    Attempts to extract or resolve a YouTube Channel ID (UC...) from a given URL or name.
    """
    # 1. Direct channel ID pattern
    match = re.search(r'(UC[\w-]{22})', url)
    if match:
        return match.group(1)

    # 2. Try fetching the page to resolve a handle or custom name to a channel ID
    # URLs like https://www.youtube.com/@AndrejKarpathy or https://www.youtube.com/c/LexFridman
    if not url.startswith('http'):
        # Assume it's a handle
        url = f"https://www.youtube.com/@{url.lstrip('@')}"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        # Search for the channelId in the page source
        # 1. Look for canonical link
        match = re.search(r'canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', response.text)
        if match:
            return match.group(1)
            
        # 2. Look for RSS link
        match = re.search(r'rel="alternate" type="application/rss\+xml" title="RSS" href="https://www\.youtube\.com/feeds/videos\.xml\?channel_id=(UC[\w-]{22})"', response.text)
        if match:
            return match.group(1)
            
        # 3. Look for script tag
        match = re.search(r'"channelId":"(UC[\w-]{22})"', response.text)
        if match:
            return match.group(1)
            
    except requests.RequestException:
        pass

    raise ValueError(f"Could not resolve Channel ID for: {url}")



def get_latest_videos(channel_id: str) -> list:
    """
    Fetches the latest videos for a given channel ID using YouTube's RSS feed.
    """

    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/xml",
    }

    response = requests.get(rss_url, headers=headers, timeout=10)

    if response.status_code != 200:
        raise ValueError(
            f"RSS request failed for channel {channel_id} "
            f"with status code {response.status_code}"
        )

    feed = feedparser.parse(response.content)

    if feed.bozo:
        raise ValueError(
            f"RSS parsing error for channel {channel_id}: "
            f"{feed.bozo_exception}"
        )

    if not feed.entries:
        raise ValueError(
            f"RSS returned no entries for channel: {channel_id}"
        )

    return feed.entries


def filter_recent_videos(entries: list, hours: int = 24) -> list:
    """
    Filters entries to only include those published within the last specified hours.
    """
    recent_videos = []
    now = datetime.now(timezone.utc)
    cutoff_time = now - timedelta(hours=hours)

    for entry in entries:
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            # feedparser returns a time.struct_time, convert it to datetime
            from time import mktime
            dt = datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
            
            if dt >= cutoff_time:
                recent_videos.append(entry)

    return recent_videos


def extract_video_id(url: str) -> str:
    """
    Extracts the video ID from a standard YouTube URL.
    """
    match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11}).*', url)
    if match:
        return match.group(1)
    raise ValueError(f"Could not extract video ID from URL: {url}")


def get_transcript(video_id: str) -> str:
    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)

        try:
            transcript = transcript_list.find_transcript(['en'])
        except NoTranscriptFound:
            transcript = transcript_list.find_generated_transcript(['en'])

        fetched = transcript.fetch()
        return " ".join([snippet.text for snippet in fetched])

    except Exception as e:
        return f"[Error: {str(e)}]"


def process_youtube_channels(channels: list) -> dict:
    """
    Main pipeline:
    1. Iterates over channels
    2. Resolves ID
    3. Fetches RSS
    4. Filters 24h
    5. Retrieves transcripts
    6. Returns structured data
    """
    result = {}

    for channel_input in channels:
        channel_data = {"videos": []}
        
        try:
            # 1. Resolve Channel ID
            channel_id = extract_channel_id_from_url(channel_input)
            
            # 2. Fetch RSS
            entries = get_latest_videos(channel_id)
            
            # Get channel name from the first entry if available (fallback to input)
            channel_name = entries[0].author if entries else channel_input
            
            # 3. Filter last 24 hours
            recent_entries = filter_recent_videos(entries, hours=24)
            
            # 4. Process each recent video
            for entry in recent_entries:
                video_url = entry.link
                title = entry.title
                published_at = entry.published
                
                try:
                    video_id = extract_video_id(video_url)
                    # 5. Get Transcript
                    transcript = get_transcript(video_id)
                except Exception as e:
                    transcript = f"[Error: Failed to process video ID: {str(e)}]"
                
                channel_data["videos"].append({
                    "title": title,
                    "video_url": video_url,
                    "published_at": published_at,
                    "transcript": transcript
                })
                
            result[channel_name] = channel_data
            
        except Exception as e:
            # If the whole channel processing fails, output structured error
            result[channel_input] = {
                "error": str(e),
                "videos": []
            }

    return result

# Simple test block (only runs if executed directly)
if __name__ == "__main__":
    import json
    
    # Test inputs (using handles and direct URLs)
    test_channels = [
        # "https://www.youtube.com/channel/UCbXgNpp0jedKWcQiULLbDTA" # Example channel ID
        "https://www.youtube.com/@TODAY"
    ]
    
    print(f"Testing YouTube Service pipeline for: {test_channels}")
    output = process_youtube_channels(test_channels)
    print(json.dumps(output, indent=2))
