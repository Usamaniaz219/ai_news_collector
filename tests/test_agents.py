import json
from types import SimpleNamespace

import pytest

import agents.curator_agent as curator_mod
import agents.digest_agent as digest_mod
import agents.email_agent as email_mod
import agents.llm_provider as llm_mod
import config
from models.curator import RankedArticle
from models.user_profile import UserProfile
from tests.conftest import fake_llm

PROFILE = UserProfile(
    name="Ada", email="ada@example.com", interests=["LLM agents"],
    background="ML engineer", goals=["ship agents"], expertise_level="advanced",
)


def ranked(i, score):
    return RankedArticle(article_id=i, article_type="openai", title=f"Article {i}",
                         summary=f"Summary {i}", url=f"https://example.com/{i}",
                         score=score, reasoning="relevant")


# --- DigestAgent -------------------------------------------------------------

def test_digest_agent_sends_every_available_field_to_the_llm(monkeypatch):
    llm = fake_llm()
    monkeypatch.setattr(digest_mod, "LLMProvider", lambda: llm)
    article = SimpleNamespace(title="New model", description="Short desc",
                              markdown_content="# Body", transcript="Spoken words")

    result = digest_mod.DigestAgent().process_article(article)

    sent = llm.generate_summary.call_args.args[0]
    for part in ("Title: New model", "Description: Short desc", "Content:\n# Body", "Transcript:\nSpoken words"):
        assert part in sent
    assert result["title"] == "New model"


def test_digest_agent_skips_the_llm_when_there_is_no_content(monkeypatch):
    llm = fake_llm()
    monkeypatch.setattr(digest_mod, "LLMProvider", lambda: llm)

    result = digest_mod.DigestAgent().process_article(SimpleNamespace(title=""))

    assert result["category"] == "Error"
    llm.generate_summary.assert_not_called()


# --- CuratorAgent ------------------------------------------------------------

FEED = {"articles": [
    {"article_id": 1, "article_type": "openai", "title": "Agents", "summary": "s",
     "url": "https://example.com/1", "score": 91, "reasoning": "Matches interests"},
]}
ARTICLES = [{"article_id": 1, "article_type": "openai", "title": "Agents",
             "summary": "s", "url": "https://example.com/1", "category": "Research"}]


@pytest.mark.parametrize("provider", ["openai", "deepseek", "gemini"])
def test_curator_parses_the_ranked_feed_for_each_provider(monkeypatch, provider):
    llm = fake_llm(provider=provider, json_reply=json.dumps(FEED))
    monkeypatch.setattr(curator_mod, "LLMProvider", lambda: llm)

    feed = curator_mod.CuratorAgent().rank_articles(PROFILE, ARTICLES)

    assert [(a.article_id, a.score) for a in feed.articles] == [(1, 91)]


def test_curator_prompt_includes_the_profile_and_articles(monkeypatch):
    llm = fake_llm(json_reply=json.dumps(FEED))
    monkeypatch.setattr(curator_mod, "LLMProvider", lambda: llm)

    curator_mod.CuratorAgent().rank_articles(PROFILE, ARTICLES)

    messages = llm.client.chat.completions.create.call_args.kwargs["messages"]
    assert "LLM agents" in messages[1]["content"]
    assert "Title: Agents" in messages[1]["content"]


def test_curator_returns_an_empty_feed_on_malformed_llm_output(monkeypatch):
    monkeypatch.setattr(curator_mod, "LLMProvider", lambda: fake_llm(json_reply="not json"))
    assert curator_mod.CuratorAgent().rank_articles(PROFILE, ARTICLES).articles == []


def test_curator_does_not_call_the_llm_without_articles(monkeypatch):
    llm = fake_llm()
    monkeypatch.setattr(curator_mod, "LLMProvider", lambda: llm)
    assert curator_mod.CuratorAgent().rank_articles(PROFILE, []).articles == []
    llm.client.chat.completions.create.assert_not_called()


# --- EmailAgent --------------------------------------------------------------

def test_email_contains_the_top_five_articles_by_score(monkeypatch):
    monkeypatch.setattr(email_mod, "LLMProvider", lambda: fake_llm(intro="Big day in AI."))
    articles = [ranked(i, score) for i, score in enumerate([40, 95, 10, 80, 60, 70, 20])]

    email = email_mod.EmailAgent().generate_email("Ada", "ada@example.com", articles)

    assert email.recipient == "ada@example.com"
    assert "Big day in AI." in email.body
    order = [line for line in email.body.splitlines() if line.startswith("### ")]
    assert order == ["### 1. Article 1", "### 2. Article 3", "### 3. Article 5",
                     "### 4. Article 4", "### 5. Article 0"]


def test_email_falls_back_to_a_template_intro_when_the_llm_fails(monkeypatch):
    llm = fake_llm()
    llm.generate_introduction.side_effect = RuntimeError("rate limited")
    monkeypatch.setattr(email_mod, "LLMProvider", lambda: llm)

    email = email_mod.EmailAgent().generate_email("Ada", "ada@example.com", [ranked(1, 50)])

    assert "here is your daily digest" in email.body


# --- LLMProvider -------------------------------------------------------------

def test_unknown_llm_provider_is_rejected(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "carrier-pigeon")
    with pytest.raises(ValueError):
        llm_mod.LLMProvider()
