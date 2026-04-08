"""Test fixtures shared across all tests."""

import json
import pytest
from pathlib import Path
from tempfile import TemporaryDirectory

from person_knowledge.core import WikiStorage, WikiConfig, SourceManager


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def wiki_dir(temp_dir):
    """Create a initialized wiki directory."""
    wiki_path = temp_dir / "test-wiki"
    storage = WikiStorage(wiki_path)
    storage.initialize()
    yield wiki_path


@pytest.fixture
def initialized_wiki(temp_dir):
    """Create a fully initialized wiki with manifest."""
    wiki_path = temp_dir / "initialized-wiki"
    storage = WikiStorage(wiki_path)
    storage.initialize()

    # Update manifest
    storage.update_manifest(last_updated="2026-04-08")

    yield wiki_path


@pytest.fixture
def wiki_storage(wiki_dir):
    """Create WikiStorage instance for initialized wiki."""
    return WikiStorage(wiki_dir)


@pytest.fixture
def wiki_config(wiki_dir):
    """Create WikiConfig instance for initialized wiki."""
    return WikiConfig(wiki_dir)


@pytest.fixture
def source_manager(initialized_wiki):
    """Create SourceManager with initialized wiki."""
    return SourceManager(initialized_wiki)