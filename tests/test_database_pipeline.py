"""Repository and processing services against a real database, with the LLM faked."""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import agents.curator_agent as curator_mod
import agents.digest_agent as digest_mod
from agents.llm_provider import LLMError
from database import repository
from database.models import AnthropicArticle, Digest, OpenAIArticle, YouTubeVideo
from services.curator_processor import process_curated_feed
from services.digest_processor import cleanup_old_digests, process_digest
from services.email_processor import generate_email
from tests.conftest import fake_llm, utc


def article(link, title="Post"):
    return SimpleNamespace(title=title, link=link, published_at=utc(2026, 12, 1),
                           summary="RSS summary", markdown_content="# Body")


def seed_sources(db):
    db.add_all([
        YouTubeVideo(video_id="yt1", title="Video", url="https://youtu.be/yt1",
                     transcript="Spoken words", published_at=utc(2026, 12, 1)),
        OpenAIArticle(title="OpenAI post", link="https://openai.com/a", published_at=utc(2026, 12, 1),
                      markdown_content="# OpenAI"),
        AnthropicArticle(title="Anthropic post", link="https://anthropic.com/a",
                         published_at=utc(2026, 12, 1), markdown_content="# Anthropic"),
    ])
    db.commit()


def test_repository_inserts_once_and_ignores_duplicates(db):
    assert repository.create_openai_article(article("https://openai.com/x")) is True
    assert repository.create_openai_article(article("https://openai.com/x")) is False
    assert repository.create_anthropic_article(article("https://anthropic.com/x")) is True
    video = SimpleNamespace(video_id="v1", title="Video", url="https://youtu.be/v1",
                            published_at=utc(2026, 12, 1))
    assert repository.create_youtube_video(video) is True
    assert repository.create_youtube_video(video) is False

    assert db.query(OpenAIArticle).count() == 1
    assert db.query(YouTubeVideo).count() == 1


def test_digest_summarises_each_new_item_exactly_once(db, monkeypatch):
    llm = fake_llm()
    monkeypatch.setattr(digest_mod, "LLMProvider", lambda: llm)
    seed_sources(db)

    process_digest(db)
    process_digest(db)  # second run must not re-summarise

    digests = db.query(Digest).order_by(Digest.article_type).all()
    assert [(d.article_type, d.title) for d in digests] == [
        ("anthropic", "Anthropic post"), ("openai", "OpenAI post"), ("youtube", "Video"),
    ]
    assert {d.url for d in digests} == {"https://youtu.be/yt1", "https://openai.com/a", "https://anthropic.com/a"}
    assert llm.generate_summary.call_count == 3


def test_temporary_llm_failures_are_retried_on_the_next_run(db, monkeypatch):
    llm = fake_llm()
    ok = llm.generate_summary.side_effect
    llm.generate_summary.side_effect = LLMError("timeout")
    monkeypatch.setattr(digest_mod, "LLMProvider", lambda: llm)
    seed_sources(db)

    process_digest(db)
    assert db.query(Digest).count() == 0

    llm.generate_summary.side_effect = ok
    process_digest(db)
    assert db.query(Digest).count() == 3


def test_cleanup_removes_only_digests_older_than_48_hours(db):
    now = datetime.now(timezone.utc)
    for i, age in enumerate([1, 47, 49, 100]):
        db.add(Digest(article_type="openai", article_id=i, url=f"u{i}", title=f"t{i}",
                      summary="s", created_at=now - timedelta(hours=age)))
    db.commit()

    assert cleanup_old_digests(db) == 2
    assert sorted(d.title for d in db.query(Digest)) == ["t0", "t1"]


def test_curated_feed_ranks_recent_digests_and_keeps_the_top_ten(db, monkeypatch):
    for i in range(12):
        db.add(Digest(article_type="openai", article_id=i, url=f"https://e.com/{i}",
                      title=f"Story {i}", summary="s", category="Research"))
    db.commit()
    ranked = {"articles": [
        {"article_id": i, "article_type": "openai", "title": f"Story {i}", "summary": "s",
         "url": f"https://e.com/{i}", "score": 100 - i, "reasoning": "r"} for i in range(12)
    ]}
    llm = fake_llm(json_reply=json.dumps(ranked))
    monkeypatch.setattr(curator_mod, "LLMProvider", lambda: llm)

    feed = process_curated_feed(db)

    assert len(feed.articles) == 10
    sent = llm.client.chat.completions.create.call_args.kwargs["messages"][1]["content"]
    assert all(f"Title: Story {i}" in sent for i in range(12))


def test_email_says_no_updates_when_nothing_was_collected(db):
    email = generate_email(db)
    assert "No updates today" in email.subject
