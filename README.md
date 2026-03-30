# AI News Collector

An automated intelligence pipeline that scrapes top AI news sources, generates concise summaries, curates personalized feeds using LLMs, and delivers a professional HTML digest right to your inbox. Designed for rapid deployment on Render via Docker.

---

## 🏗️ Architecture & Dataflow

The system relies on a scheduled pipeline (triggered via cron or API) that interacts with various independent modules:

```mermaid
graph TD
    Trigger[FastAPI /run or Cron] --> Scrapers
    
    subgraph Scraping Layer
        Scrapers[Scraper Orchestrator] --> YT[YouTube Scraper]
        Scrapers --> Anthropic[Anthropic Scraper]
        Scrapers --> OpenAI[OpenAI Scraper]
    end

    YT --> DB[(PostgreSQL Database)]
    Anthropic --> DB
    OpenAI --> DB

    subgraph Processing Layer
        DB --> Processor[Digest Processor]
        Processor -->|Generates Summaries| DB
        
        DB --> Curator[Curator Agent]
        Curator -->|Scores & Ranks| RankedFeed[Personalized Feed]
    end

    subgraph Delivery Layer
        RankedFeed --> EmailPipeline[Email Pipeline]
        EmailPipeline -->|Formats HTML & Sends| Inbox((User Inbox))
    end
```

### Dataflow Breakdown:
1. **Scraping**: Fetches the latest content from configured sources (e.g., YouTube channels, Anthropic blog, OpenAI RSS).
2. **Storage**: Saves the raw data into a PostgreSQL database to prevent duplicate processing.
3. **Digest Processing**: Processes raw text and uses an LLM to generate concise, readable summaries.
4. **Curation**: An intelligent curator agent reviews the summarized digests, ranks them against user preferences (via prompts), and creates a top-ranked feed.
5. **Delivery**: Converts the curated Markdown feed into rich HTML and sends an email via SMTP.

---

## ✨ Features
- **Multi-Source Scraping**: Extensible architecture to add any RSS, HTML, or API-based scraper.
- **AI-Powered Summarization**: Condenses long articles and video transcripts into bite-sized insights.
- **Smart Curation**: Scores content relevance based on your personal or team preferences.
- **Rich Email Delivery**: Converts markdown to beautiful HTML emails.
- **Background Tasks**: Seamless API via FastAPI; tasks run without blocking the main event loop.
- **Automated Deployments**: fully configured `Dockerfile` and `render.yaml` for Render (or any Docker-compatible cloud).

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- PostgreSQL (Local or Cloud URL)
- LLM API Keys (OpenAI, Anthropic, or DeepSeek depending on your configuration)
- Gmail SMTP credentials (App Password)

### 1. Local Installation

```bash
# Clone the repository
git clone https://github.com/Usamaniaz219/ai_news_collector/tree/main
cd ai_news_collector

# Create a virtual environment and install dependencies from pyproject.toml
# (uv sync will automatically create .venv and install the dependencies)
uv sync
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Environment Variables

Create a `.env` file in the root directory:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost/dbname

# API Keys
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-...

# Email Settings
SMTP_EMAIL=your-email@gmail.com
SMTP_PASSWORD=your-app-password
RECIPIENT_EMAIL=recipient@example.com
```

### 3. Running Locally

**Start the FastAPI Web Server:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Once running, you can manually trigger a pipeline run by hitting the endpoint:
`POST http://localhost:8000/run`

**Run as a CLI Tool (Standalone):**
If you just want to run the pipeline once without the web server, you can execute the runner directly:
```bash
python app/runner.py
```

---

## 🐳 Docker Deployment

To build and run the application via Docker:

```bash
# Build the image
docker build -t ai-news-collector .

# Run the container
docker run -p 8000:8000 --env-file .env ai-news-collector
```

## ☁️ Deploying to Render

This repository includes a `render.yaml` blueprint. 

1. Connect your repository to Render.
2. Select **New** > **Blueprint**.
3. Render will automatically provision:
   - A managed **PostgreSQL** instance.
   - The **Web Service** running your FastAPI app via Docker.
   - A **Cron Job** (if configured) calling `curl -X POST http://web-service/run` to trigger daily updates.

## 📡 API Reference

- `GET /` - Health check. Returns service status.
- `GET /status` - Returns whether a pipeline is currently actively running.
- `POST /run` - Manually triggers the pipeline logic in a background task. 

## 🛠️ Extending the Project

To add a new data source:
1. Create a new scraper in `app/scrapers/`. Ensure it inherits from your base abstraction or matches the standard API.
2. Add your repository storage methods in `app/database/repository.py`.
3. Call your scraper directly inside `app/runner.py`'s `run_scrapers()` function.

---
*Built with ❤️ for AI Enthusiasts.*
