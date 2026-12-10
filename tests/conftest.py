"""Shared fixtures. LLM providers and the network are faked; the database is real.

Set TEST_DATABASE_URL (CI points it at a PostgreSQL service) to test against
Postgres. Without it the tests use a throwaway SQLite file.
"""
import os
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine

from database import session as db_session
from database.models import Base


@pytest.fixture
def db(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    engine = create_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    # Rebind the app's session factory, which repository and services import directly.
    db_session.SessionLocal.configure(bind=engine)
    session = db_session.SessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def fake_llm(provider="openai", json_reply="{}", intro="Hello from the LLM."):
    """An LLMProvider stand-in whose OpenAI-style client returns `json_reply`."""
    llm = MagicMock()
    llm.provider = provider
    llm.model = "test-model"
    message = MagicMock(content=json_reply)
    llm.client.chat.completions.create.return_value = MagicMock(choices=[MagicMock(message=message)])
    llm.client.models.generate_content.return_value = MagicMock(text=json_reply)
    llm.generate_introduction.return_value = intro
    llm.generate_summary.side_effect = lambda content: {
        "title": content.splitlines()[0].removeprefix("Title: "),
        "summary": f"Summary of {len(content)} chars.",
        "category": "Research",
    }
    return llm


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)
