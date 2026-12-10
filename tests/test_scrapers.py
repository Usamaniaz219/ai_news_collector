"""Feed parsing with the network faked. Page fetching and Docling conversion are not exercised."""
from datetime import timedelta
from types import SimpleNamespace

import pytest

import scrapers.youtube_scraper as yt_mod
from scrapers.anthropic_scraper import AnthropicScraper
from scrapers.openai_scraper import OpenAIScraper
from tests.conftest import utc

RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel>
  <item><title>Inside window</title><link>https://example.com/new</link>
        <pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate><description>Fresh</description></item>
  <item><title>Too old</title><link>https://example.com/old</link>
        <pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item>
  <item><title>No link</title><pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate></item>
  <item><title>Bad date</title><link>https://example.com/bad</link><pubDate>someday</pubDate></item>
</channel></rss>"""


def fake_response(content):
    return SimpleNamespace(content=content, raise_for_status=lambda: None)


@pytest.fixture(params=[AnthropicScraper, lambda: OpenAIScraper("https://openai.com/news/rss.xml")],
                ids=["anthropic", "openai"])
def scraper(request, monkeypatch):
    s = request.param()
    monkeypatch.setattr(s.session, "get", lambda *a, **k: fake_response(RSS))
    monkeypatch.setattr(s, "enrich_with_markdown", lambda articles: articles)
    return s


def test_rss_items_without_a_link_or_valid_date_are_skipped(scraper):
    articles = scraper.fetch_articles()
    assert [a.title for a in articles] == ["Inside window", "Too old"]
    assert articles[0].summary == "Fresh"
    assert articles[0].published_at == utc(2026, 12, 8, 10)


def test_articles_are_filtered_to_the_requested_window(scraper):
    articles = scraper.get_articles(utc(2026, 12, 7), utc(2026, 12, 9))
    assert [a.link for a in articles] == ["https://example.com/new"]


def test_broken_xml_returns_no_articles(scraper, monkeypatch):
    monkeypatch.setattr(scraper.session, "get", lambda *a, **k: fake_response(b"<rss><unclosed>"))
    assert scraper.fetch_articles() == []


ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><id>yt:video:NEW1</id><title>New</title><link href="https://youtu.be/NEW1"/>
         <published>2026-12-08T10:00:00+00:00</published></entry>
  <entry><id>yt:video:OLD1</id><title>Old</title><link href="https://youtu.be/OLD1"/>
         <published>2026-10-01T10:00:00+00:00</published></entry>
</feed>"""


def test_youtube_keeps_videos_in_the_window_and_drops_failed_transcripts(monkeypatch):
    monkeypatch.setattr(yt_mod.requests, "get", lambda *a, **k: fake_response(ATOM))
    scraper = yt_mod.YouTubeScraper()
    monkeypatch.setattr(scraper, "get_video_metadata", lambda vid: yt_mod.ChannelVideo(
        video_id=vid, title="New", url=f"https://youtu.be/{vid}"))
    monkeypatch.setattr(scraper, "get_transcript",
                        lambda vid: yt_mod.Transcript(text="[Error: transcripts disabled]"))

    end = utc(2026, 12, 9)
    videos = scraper.get_videos("channel", end - timedelta(days=7), end)

    assert [v.video_id for v in videos] == ["NEW1"]
    assert videos[0].published_at == utc(2026, 12, 8, 10)
    assert videos[0].transcript is None
