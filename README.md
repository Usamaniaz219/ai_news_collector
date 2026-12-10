# AI News Collector

[![CI](https://github.com/Usamaniaz219/ai_news_collector/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/Usamaniaz219/ai_news_collector/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Playwright](https://img.shields.io/badge/Playwright-2EAD33)](https://playwright.dev/)
[![LLMs: OpenAI | Gemini | DeepSeek](https://img.shields.io/badge/LLMs-OpenAI%20%7C%20Gemini%20%7C%20DeepSeek-412991)](#features)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A multi-agent pipeline that collects the latest AI news, summarizes it with an LLM, ranks it against your personal interests, and emails you a daily digest of the top stories.

It pulls from YouTube channels, the Anthropic news feed and the OpenAI news feed, stores everything in PostgreSQL, and uses three LLM agents (digest, curator and email) to turn raw content into a short, personalized briefing.

## How it works

```
 Scrapers                  PostgreSQL            LLM agents                       Output
┌──────────────────┐      ┌────────────┐      ┌────────────────────────────┐
│ YouTube (RSS +   │      │ youtube_   │      │ 1. Digest agent            │
│   transcripts)   │──┐   │   videos   │      │    summarize + categorize  │
│ Anthropic news   │  ├──▶│ anthropic_ │─────▶│ 2. Curator agent           │──▶  HTML email
│   (RSS + Docling)│  │   │   articles │      │    score 0–100 vs profile  │     (top 5 stories)
│ OpenAI news      │──┘   │ openai_    │      │ 3. Email agent             │
│   (RSS + Docling)│      │   articles │      │    write intro + digest    │
└──────────────────┘      │ digest     │      └────────────────────────────┘
                          └────────────┘
```

1. **Scrape.** Fetches items published in a recent time window:
   - **YouTube:** reads each channel's RSS feed and pulls the video transcript with `youtube-transcript-api`.
   - **Anthropic and OpenAI:** read their news RSS feeds, then download each article and convert it to Markdown with [Docling](https://github.com/docling-project/docling). Requests go through `curl_cffi` first, with a headless Playwright browser as a fallback when a site returns 403.
2. **Store.** Saves videos and articles to PostgreSQL with SQLAlchemy, skipping duplicates by URL or video ID.
3. **Digest.** The digest agent writes a 2–3 sentence summary and assigns a category to each new item. Digest entries older than 48 hours are cleaned up automatically.
4. **Curate.** The curator agent compares every digest entry with your profile (interests, background, goals and expertise level), gives it a relevance score from 0 to 100 with a short reason, and keeps the top 10.
5. **Email.** The email agent picks the top 5, writes a personalized introduction, and sends the digest as a styled HTML email (with a plain-text fallback) over SMTP.

## Features

- **Multiple LLM providers:** OpenAI, Google Gemini or DeepSeek, chosen with one environment variable.
- **Personalized ranking** driven by a simple JSON user profile.
- **Robust scraping:** browser-like requests with a Playwright fallback for pages that block bots.
- **Full-text understanding:** article pages and video transcripts are summarized, not just headlines.
- **Structured outputs:** agents return JSON validated by Pydantic models.
- **PostgreSQL in Docker** for persistent storage.

## Tech stack

| Area | Tools |
| --- | --- |
| Language | Python 3.13, managed with [uv](https://docs.astral.sh/uv/) |
| LLMs | OpenAI, Google Gemini (`google-genai`), DeepSeek (OpenAI-compatible API) |
| Scraping | `feedparser`, `curl_cffi`, Playwright, BeautifulSoup, Docling, `youtube-transcript-api` |
| Data | PostgreSQL 15, SQLAlchemy, Pydantic |
| Delivery | `smtplib` (SSL), `markdown` for HTML rendering |
| Infrastructure | Docker Compose |

## Project structure

```
ai_news_collector/
├── app/
│   ├── runner.py              # Pipeline entry point: scrape → digest → curate → email
│   ├── config.py              # Loads settings from docker/.env
│   ├── agents/
│   │   ├── llm_provider.py    # OpenAI / Gemini / DeepSeek wrapper
│   │   ├── digest_agent.py    # Summarizes and categorizes items
│   │   ├── curator_agent.py   # Scores items against the user profile
│   │   └── email_agent.py     # Writes the digest email
│   ├── scrapers/
│   │   ├── youtube_scraper.py
│   │   ├── anthropic_scraper.py
│   │   └── openai_scraper.py
│   ├── services/              # Orchestration for each pipeline stage and SMTP sending
│   ├── database/              # SQLAlchemy models, session, repository, table creation
│   ├── models/                # Pydantic models (curated feed, email, user profile)
│   └── data/user_profile.example.json # Template for your interests, used for ranking
├── docker/
│   └── docker-compose.yml     # PostgreSQL service
├── tests/                     # Pytest suite and manual verification scripts
├── pyproject.toml
└── uv.lock
```

## Getting started

### Prerequisites

- Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker Desktop (for PostgreSQL)
- An API key for OpenAI, Gemini or DeepSeek
- A Gmail account with an [app password](https://support.google.com/accounts/answer/185833) (or any SMTP server) to send the digest

### 1. Install dependencies

```bash
git clone https://github.com/Usamaniaz219/ai_news_collector.git
cd ai_news_collector
uv sync
uv run playwright install chromium
```

### 2. Configure environment variables

Create `docker/.env` (it is git-ignored):

```env
# LLM: openai | gemini | deepseek
LLM_PROVIDER=openai
LLM_MODEL=gpt-4.1-mini
OPENAI_API_KEY=
GEMINI_API_KEY=
DEEPSEEK_API_KEY=

# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=ai_news_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# Email (Gmail SMTP over SSL)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=465
SMTP_USERNAME=you@gmail.com
SMTP_PASSWORD=your-app-password
```

Only the API key for your chosen `LLM_PROVIDER` is required. If the SMTP credentials are empty, the pipeline still runs and prints the email, but skips sending it.

### 3. Start PostgreSQL and create the tables

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml up -d
cd app
uv run python -m database.create_tables
```

### 4. Set your profile

Copy the example profile and fill in your details. `user_profile.json` is git-ignored, so your email stays private:

```bash
cp app/data/user_profile.example.json app/data/user_profile.json
```

The digest is sent to the `email` in this file, and the curator ranks articles using the rest:

```json
{
  "name": "Your Name",
  "email": "you@example.com",
  "interests": ["LLMs", "AI Agents", "Computer Vision"],
  "background": "Machine Learning Engineer working on production AI systems.",
  "goals": ["Track new model releases", "Learn about production AI systems"],
  "expertise_level": "advanced"
}
```

To follow different YouTube channels, edit `YOUTUBE_CHANNELS` in `app/config.py`.

### 5. Run the pipeline

From the `app/` directory:

```bash
uv run python runner.py
```

This scrapes the last 72 hours of content, generates digests, prints your ranked feed, and sends the email. To run on a schedule, point cron or Windows Task Scheduler at this command.

## Tests

```bash
uv run pytest -v
```

The test suite fakes the LLM providers, SMTP and the network, so it needs no API keys and sends nothing. It covers the digest, curator and email agents (OpenAI, DeepSeek and Gemini response handling), the repository and the digest, curation and email services against a real database, and feed parsing in the YouTube, Anthropic and OpenAI scrapers.

The database tests use a throwaway SQLite file by default. To run them against PostgreSQL, as CI does, set `TEST_DATABASE_URL`:

```bash
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_news_test uv run pytest -v
```

The other scripts in `tests/` (`verify_scrapers.py`, `verify_curator.py`, `check_docling.py`, `debug_scraper.py`) are manual checks that call live feeds and APIs.

## License

Released under the [MIT License](LICENSE).
