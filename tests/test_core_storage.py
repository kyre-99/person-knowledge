"""Tests for WikiStorage module."""

import json
from pathlib import Path

from person_knowledge.core import WikiStorage


class TestWikiStorageInit:
    """Tests for wiki initialization."""

    def test_initialize_creates_all_directories(self, temp_dir: Path) -> None:
        """Test that initialization creates all required directories."""
        wiki_path = temp_dir / "test-wiki"
        storage = WikiStorage(wiki_path)
        storage.initialize()

        # Check raw directories
        for subdir in WikiStorage.RAW_SUBDIRS:
            assert (wiki_path / "raw" / subdir).exists()
            assert (wiki_path / "raw" / subdir).is_dir()

        # Check wiki directories
        for subdir in WikiStorage.WIKI_SUBDIRS:
            assert (wiki_path / "wiki" / subdir).exists()
            assert (wiki_path / "wiki" / subdir).is_dir()

        # Check system directories
        assert (wiki_path / ".wiki").exists()
        assert (wiki_path / ".wiki" / "cache").exists()

    def test_initialize_creates_json_files(self, temp_dir: Path) -> None:
        """Test that initialization creates JSON files with correct content."""
        wiki_path = temp_dir / "test-wiki"
        storage = WikiStorage(wiki_path)
        storage.initialize()

        # Check sources.json
        sources_path = wiki_path / "raw" / "sources.json"
        assert sources_path.exists()
        sources_data = json.loads(sources_path.read_text())
        assert sources_data == {"sources": []}

        # Check graph.json
        graph_path = wiki_path / ".wiki" / "graph.json"
        assert graph_path.exists()
        graph_data = json.loads(graph_path.read_text())
        assert graph_data == {"nodes": [], "edges": []}

        # Check manifest.json
        manifest_path = wiki_path / ".wiki" / "manifest.json"
        assert manifest_path.exists()
        manifest_data = json.loads(manifest_path.read_text())
        assert manifest_data["pages"] == 0
        assert manifest_data["sources"] == 0

    def test_initialize_creates_markdown_files(self, temp_dir: Path) -> None:
        """Test that initialization creates markdown files."""
        wiki_path = temp_dir / "test-wiki"
        storage = WikiStorage(wiki_path)
        storage.initialize()

        # Check index.md
        index_path = wiki_path / "wiki" / "index.md"
        assert index_path.exists()
        content = index_path.read_text()
        assert "# Wiki Index" in content

        # Check log.md
        log_path = wiki_path / "wiki" / "log.md"
        assert log_path.exists()
        content = log_path.read_text()
        assert "# Wiki Log" in content

        # Check CLAUDE.md
        claude_path = wiki_path / "CLAUDE.md"
        assert claude_path.exists()
        content = claude_path.read_text()
        assert "Personal Knowledge Wiki" in content

    def test_initialize_existing_directory(self, temp_dir: Path) -> None:
        """Test initialization on existing directory."""
        wiki_path = temp_dir / "existing-wiki"
        wiki_path.mkdir()

        storage = WikiStorage(wiki_path)
        storage.initialize()

        assert storage.is_initialized()

    def test_is_initialized_returns_false_for_empty_dir(self, temp_dir: Path) -> None:
        """Test is_initialized returns False for empty directory."""
        wiki_path = temp_dir / "empty-wiki"
        wiki_path.mkdir()

        storage = WikiStorage(wiki_path)
        assert not storage.is_initialized()

    def test_is_initialized_returns_true_after_init(self, wiki_dir: Path) -> None:
        """Test is_initialized returns True after initialization."""
        storage = WikiStorage(wiki_dir)
        assert storage.is_initialized()


class TestWikiStorageManifest:
    """Tests for manifest operations."""

    def test_get_manifest_returns_correct_data(self, wiki_dir: Path) -> None:
        """Test get_manifest returns correct initial data."""
        storage = WikiStorage(wiki_dir)
        manifest = storage.get_manifest()

        assert manifest["pages"] == 0
        assert manifest["sources"] == 0
        assert manifest["entities"] == 0
        assert manifest["topics"] == 0
        assert manifest["comparisons"] == 0

    def test_update_manifest_updates_values(self, wiki_dir: Path) -> None:
        """Test update_manifest correctly updates values."""
        storage = WikiStorage(wiki_dir)
        storage.update_manifest(sources=5, pages=10)

        manifest = storage.get_manifest()
        assert manifest["sources"] == 5
        assert manifest["pages"] == 10
        assert manifest["last_updated"] is not None

    def test_update_manifest_preserves_other_values(self, wiki_dir: Path) -> None:
        """Test update_manifest preserves values not being updated."""
        storage = WikiStorage(wiki_dir)
        storage.update_manifest(sources=5)
        storage.update_manifest(pages=10)

        manifest = storage.get_manifest()
        assert manifest["sources"] == 5
        assert manifest["pages"] == 10


class TestWikiStorageCounts:
    """Tests for counting sources and pages."""

    def test_count_sources_empty_wiki(self, wiki_dir: Path) -> None:
        """Test count_sources returns 0 for empty wiki."""
        storage = WikiStorage(wiki_dir)
        assert storage.count_sources() == 0

    def test_count_sources_with_sources(self, wiki_dir: Path) -> None:
        """Test count_sources returns correct count."""
        storage = WikiStorage(wiki_dir)

        # Add sources to sources.json
        sources_path = wiki_dir / "raw" / "sources.json"
        sources_data = {"sources": [
            {"id": "src_001", "title": "Article 1"},
            {"id": "src_002", "title": "Article 2"},
            {"id": "src_003", "title": "Article 3"},
        ]}
        sources_path.write_text(json.dumps(sources_data))

        assert storage.count_sources() == 3

    def test_count_pages_empty_wiki(self, wiki_dir: Path) -> None:
        """Test count_pages returns zeros for empty wiki."""
        storage = WikiStorage(wiki_dir)
        counts = storage.count_pages()

        assert counts["entities"] == 0
        assert counts["topics"] == 0
        assert counts["comparisons"] == 0

    def test_count_pages_with_pages(self, wiki_dir: Path) -> None:
        """Test count_pages returns correct counts."""
        storage = WikiStorage(wiki_dir)

        # Create some page files
        (wiki_dir / "wiki" / "entities" / "person--john.md").write_text("# John")
        (wiki_dir / "wiki" / "entities" / "concept--ml.md").write_text("# ML")
        (wiki_dir / "wiki" / "topics" / "topic--ai.md").write_text("# AI")

        counts = storage.count_pages()
        assert counts["entities"] == 2
        assert counts["topics"] == 1
        assert counts["comparisons"] == 0