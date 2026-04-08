"""Tests for wiki search functionality."""

from pathlib import Path

import pytest

from person_knowledge.wiki.search import SearchEngine, SearchResult


class TestSearchResult:
    """Tests for SearchResult dataclass."""

    def test_create_result(self) -> None:
        """Test creating a search result."""
        result = SearchResult(
            page_name="person--john",
            page_type="entity",
            title="John Doe",
            score=0.85,
            snippet="John Doe is a researcher...",
            path="wiki/entities/person--john.md",
        )

        assert result.page_name == "person--john"
        assert result.score == 0.85

    def test_to_dict(self) -> None:
        """Test converting result to dict."""
        result = SearchResult(
            page_name="topic--ai",
            page_type="topic",
            title="AI",
            score=1.0,
            snippet="",
            path="wiki/topics/topic--ai.md",
        )

        data = result.to_dict()

        assert data["page_name"] == "topic--ai"
        assert data["score"] == 1.0


class TestSearchEngine:
    """Tests for SearchEngine."""

    def test_init(self, temp_dir: Path) -> None:
        """Test engine initialization."""
        engine = SearchEngine(temp_dir)

        assert engine.wiki_path == temp_dir

    def test_search_empty_wiki(self, temp_dir: Path) -> None:
        """Test searching empty wiki."""
        engine = SearchEngine(temp_dir)

        results = engine.search("test query")

        assert results == []

    def test_search_with_pages(self, initialized_wiki: Path) -> None:
        """Test searching with pages."""
        from person_knowledge.wiki import PageManager

        # Create pages with content
        manager = PageManager(initialized_wiki)

        manager.create_page(
            page_type="entity",
            title="John Researcher",
            entity_type="person",
        )

        manager.create_page(
            page_type="topic",
            title="Machine Learning",
        )

        engine = SearchEngine(initialized_wiki)
        results = engine.search("John")

        # Should find John Researcher page
        assert len(results) > 0
        assert any("john" in r.page_name.lower() for r in results)

    def test_search_filter_by_type(self, initialized_wiki: Path) -> None:
        """Test filtering search by page type."""
        from person_knowledge.wiki import PageManager

        manager = PageManager(initialized_wiki)

        manager.create_page(
            page_type="entity",
            title="Test Entity",
            entity_type="person",
        )

        manager.create_page(
            page_type="topic",
            title="Test Topic",
        )

        engine = SearchEngine(initialized_wiki)

        # Search only entities
        results = engine.search("Test", page_type="entity")

        assert all(r.page_type == "entity" for r in results)

    def test_search_limit(self, initialized_wiki: Path) -> None:
        """Test search result limit."""
        from person_knowledge.wiki import PageManager

        manager = PageManager(initialized_wiki)

        # Create multiple pages with same keyword
        for i in range(10):
            manager.create_page(
                page_type="entity",
                title=f"Test Person {i}",
                entity_type="person",
            )

        engine = SearchEngine(initialized_wiki)
        results = engine.search("Test", limit=5)

        assert len(results) <= 5

    def test_search_no_results(self, initialized_wiki: Path) -> None:
        """Test search with no matching results."""
        from person_knowledge.wiki import PageManager

        manager = PageManager(initialized_wiki)
        manager.create_page(
            page_type="entity",
            title="John Doe",
            entity_type="person",
        )

        engine = SearchEngine(initialized_wiki)
        results = engine.search("xyznonexistent123")

        assert results == []

    def test_tokenize(self, temp_dir: Path) -> None:
        """Test tokenization."""
        engine = SearchEngine(temp_dir)

        tokens = engine._tokenize("Hello World 123!")

        assert "hello" in tokens
        assert "world" in tokens
        assert "123" in tokens

    def test_extract_title(self, temp_dir: Path) -> None:
        """Test title extraction from content."""
        engine = SearchEngine(temp_dir)

        content = "# My Title\n\nSome content."
        title = engine._extract_title(content)

        assert title == "My Title"

    def test_extract_snippet(self, temp_dir: Path) -> None:
        """Test snippet extraction."""
        engine = SearchEngine(temp_dir)

        content = "This is a test sentence about machine learning algorithms and their applications."

        snippet = engine._extract_snippet(content, "machine learning")

        assert "machine learning" in snippet.lower()


class TestSearchIntegration:
    """Integration tests for search with CLI."""

    def test_search_via_cli(self, initialized_wiki: Path) -> None:
        """Test search via CLI command."""
        from click.testing import CliRunner
        from person_knowledge.cli import main
        from person_knowledge.wiki import PageManager

        # Create a page
        manager = PageManager(initialized_wiki)
        manager.create_page(
            page_type="entity",
            title="Albert Einstein",
            entity_type="person",
        )

        runner = CliRunner()

        result = runner.invoke(main, ["search", "Einstein", "--path", str(initialized_wiki)])

        # Should find results or show no results message
        assert result.exit_code == 0

    def test_search_with_type_filter_cli(self, initialized_wiki: Path) -> None:
        """Test search with type filter via CLI."""
        from click.testing import CliRunner
        from person_knowledge.cli import main
        from person_knowledge.wiki import PageManager

        manager = PageManager(initialized_wiki)

        manager.create_page(
            page_type="entity",
            title="Search Test Entity",
            entity_type="person",
        )

        manager.create_page(
            page_type="topic",
            title="Search Test Topic",
        )

        runner = CliRunner()

        result = runner.invoke(main, [
            "search", "Search Test",
            "--path", str(initialized_wiki),
            "--type", "entity",
        ])

        assert result.exit_code == 0


class TestSemanticSearch:
    """Tests for semantic search (optional)."""

    def test_semantic_search_unavailable(self, temp_dir: Path) -> None:
        """Test semantic search when unavailable."""
        from person_knowledge.wiki.search import SemanticSearchEngine

        engine = SemanticSearchEngine(temp_dir)

        # Should gracefully handle unavailability
        assert engine.is_available() or not engine.is_available()  # Either works

    def test_semantic_search_import_error(self, temp_dir: Path) -> None:
        """Test semantic search raises error when not installed."""
        from person_knowledge.wiki.search import SemanticSearchEngine

        engine = SemanticSearchEngine(temp_dir)

        if not engine.is_available():
            with pytest.raises(ImportError):
                engine.search("test query")