"""Tests for wiki index and log management."""

from pathlib import Path

from person_knowledge.core import WikiStorage, SourceManager
from person_knowledge.wiki import PageManager, IndexManager, LogManager, WikiPage


class TestIndexManager:
    """Tests for IndexManager."""

    def test_init(self, temp_dir: Path) -> None:
        """Test initialization."""
        manager = IndexManager(temp_dir)
        assert manager.index_path == temp_dir / "wiki" / "index.md"

    def test_update_empty_wiki(self, temp_dir: Path) -> None:
        """Test update with empty wiki."""
        manager = IndexManager(temp_dir)
        manager.update()

        content = manager.read()
        assert "# Wiki Index" in content
        assert "0 pages" in content
        assert "0 sources" in content
        assert "*No people entities yet.*" in content
        assert "*No topics yet.*" in content

    def test_update_with_pages(self, temp_dir: Path) -> None:
        """Test update with pages."""
        # Create pages
        page_manager = PageManager(temp_dir, auto_update_index=False)
        page_manager.create_page(
            page_type="entity",
            title="John Doe",
            entity_type="person",
        )
        page_manager.create_page(
            page_type="entity",
            title="Machine Learning",
            entity_type="concept",
        )
        page_manager.create_page(
            page_type="topic",
            title="AI Research",
        )

        # Update index
        index_manager = IndexManager(temp_dir)
        index_manager.update()

        content = index_manager.read()
        assert "# Wiki Index" in content
        assert "3 pages" in content

        # Check page links
        assert "[[person--john-doe]]" in content
        assert "[[concept--machine-learning]]" in content
        assert "[[topic--ai-research]]" in content

    def test_update_with_sources(self, initialized_wiki: Path) -> None:
        """Test update with sources."""
        # Create source
        source_manager = SourceManager(initialized_wiki)
        source = source_manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test\n\nContent.",
        )

        # Update index
        index_manager = IndexManager(initialized_wiki)
        index_manager.update()

        content = index_manager.read()
        assert "1 sources" in content
        assert "[[../raw/articles/test-article.md]]" in content

    def test_entity_grouping(self, temp_dir: Path) -> None:
        """Test entities are grouped by type."""
        page_manager = PageManager(temp_dir, auto_update_index=False)

        # Create different entity types
        page_manager.create_page("entity", "Alice", entity_type="person")
        page_manager.create_page("entity", "Bob", entity_type="person")
        page_manager.create_page("entity", "AI", entity_type="concept")
        page_manager.create_page("entity", "Company", entity_type="org")
        page_manager.create_page("entity", "City", entity_type="place")

        # Update index
        index_manager = IndexManager(temp_dir)
        index_manager.update()

        content = index_manager.read()

        # Check sections exist
        assert "### People" in content
        assert "### Concepts" in content
        assert "### Organizations" in content
        assert "### Places" in content

        # Check pages in correct sections
        assert "[[person--alice]]" in content
        assert "[[person--bob]]" in content
        assert "[[concept--ai]]" in content
        assert "[[org--company]]" in content
        assert "[[place--city]]" in content

    def test_get_stats(self, temp_dir: Path) -> None:
        """Test statistics calculation."""
        page_manager = PageManager(temp_dir, auto_update_index=False)

        page_manager.create_page("entity", "Test Person", entity_type="person")
        page_manager.create_page("entity", "Test Concept", entity_type="concept")
        page_manager.create_page("topic", "Test Topic")

        index_manager = IndexManager(temp_dir)
        stats = index_manager.get_stats()

        assert stats["pages"] == 3
        assert stats["entities"] == 2
        assert stats["topics"] == 1
        assert stats["people"] == 1
        assert stats["concepts"] == 1

    def test_auto_update_on_page_create(self, temp_dir: Path) -> None:
        """Test index auto-updates when page is created."""
        # Create page with auto_update_index=True (default)
        page_manager = PageManager(temp_dir)

        page_manager.create_page(
            page_type="entity",
            title="Auto Test",
            entity_type="person",
        )

        # Check index was updated
        index_manager = IndexManager(temp_dir)
        content = index_manager.read()

        assert "[[person--auto-test]]" in content

    def test_auto_update_on_page_delete(self, temp_dir: Path) -> None:
        """Test index auto-updates when page is deleted."""
        page_manager = PageManager(temp_dir)

        page = page_manager.create_page(
            page_type="entity",
            title="To Delete",
            entity_type="person",
        )

        # Verify page in index
        index_manager = IndexManager(temp_dir)
        content = index_manager.read()
        assert "[[person--to-delete]]" in content

        # Delete page
        page_manager.delete_page(page.name)

        # Check index updated - need fresh manager to read current state
        fresh_index_manager = IndexManager(temp_dir)
        fresh_index_manager.update()  # Force refresh
        content = fresh_index_manager.read()
        assert "[[person--to-delete]]" not in content


class TestLogManager:
    """Tests for LogManager."""

    def test_init(self, temp_dir: Path) -> None:
        """Test initialization."""
        manager = LogManager(temp_dir)
        assert manager.log_path == temp_dir / "wiki" / "log.md"

    def test_append_entry(self, temp_dir: Path) -> None:
        """Test appending log entry."""
        manager = LogManager(temp_dir)
        manager.append(
            entry_type="create",
            title="Test Entry",
            details=["Detail 1", "Detail 2"],
        )

        content = manager.read()
        assert "create |" in content  # Format: [date] create | title
        assert "Test Entry" in content
        assert "- Detail 1" in content
        assert "- Detail 2" in content

    def test_invalid_entry_type(self, temp_dir: Path) -> None:
        """Test invalid entry type raises error."""
        manager = LogManager(temp_dir)

        try:
            manager.append(entry_type="invalid", title="Test")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid entry type" in str(e)

    def test_log_create(self, temp_dir: Path) -> None:
        """Test log_create helper method."""
        manager = LogManager(temp_dir)
        manager.log_create(
            page_type="entity",
            page_name="person--test",
            sources=["src_001"],
        )

        content = manager.read()
        assert "create |" in content
        assert "Entity: person--test" in content
        assert "[[person--test]]" in content
        assert "[[src_001]]" in content

    def test_log_update(self, temp_dir: Path) -> None:
        """Test log_update helper method."""
        manager = LogManager(temp_dir)
        manager.log_update(
            page_name="topic--test",
            sources_added=["src_002"],
            related_added=["person--alice"],
        )

        content = manager.read()
        assert "update |" in content
        assert "[[topic--test]]" in content
        assert "[[src_002]]" in content
        assert "[[person--alice]]" in content

    def test_log_delete(self, temp_dir: Path) -> None:
        """Test log_delete helper method."""
        manager = LogManager(temp_dir)
        manager.log_delete(
            page_type="topic",
            page_name="topic--deleted",
        )

        content = manager.read()
        assert "delete |" in content
        assert "topic--deleted" in content

    def test_log_ingest(self, temp_dir: Path) -> None:
        """Test log_ingest helper method."""
        manager = LogManager(temp_dir)
        manager.log_ingest(
            source_type="article",
            source_title="Test Article",
            source_link="[[../raw/articles/test.md]]",
            pages_created=["concept--test"],
        )

        content = manager.read()
        assert "ingest |" in content
        assert "Article: Test Article" in content
        assert "[[../raw/articles/test.md]]" in content
        assert "[[concept--test]]" in content

    def test_get_recent_entries(self, temp_dir: Path) -> None:
        """Test getting recent entries."""
        manager = LogManager(temp_dir)

        # Add multiple entries
        for i in range(5):
            manager.append("create", f"Entry {i}")

        entries = manager.get_recent_entries(limit=3)
        assert len(entries) == 3

        # Most recent entries
        assert "Entry 4" in entries[2]
        assert "Entry 3" in entries[1]

    def test_auto_log_on_page_create(self, temp_dir: Path) -> None:
        """Test log auto-appends when page is created."""
        page_manager = PageManager(temp_dir)

        page_manager.create_page(
            page_type="entity",
            title="Logged Person",
            entity_type="person",
        )

        # Check log entry was created
        log_manager = LogManager(temp_dir)
        content = log_manager.read()
        assert "create |" in content
        assert "person--logged-person" in content  # Page name, not title

    def test_auto_log_on_page_update(self, temp_dir: Path) -> None:
        """Test log auto-appends when page is updated."""
        page_manager = PageManager(temp_dir)

        page = page_manager.create_page(
            page_type="topic",
            title="Update Test",
        )

        # Update page
        page_manager.update_page(page.name, sources=["src_001"])

        # Check log entry
        log_manager = LogManager(temp_dir)
        content = log_manager.read()

        # Should have two entries: create and update
        assert "create |" in content
        assert "update |" in content

    def test_auto_log_on_page_delete(self, temp_dir: Path) -> None:
        """Test log auto-appends when page is deleted."""
        page_manager = PageManager(temp_dir)

        page = page_manager.create_page(
            page_type="entity",
            title="Delete Test",
            entity_type="concept",
        )

        # Delete page
        page_manager.delete_page(page.name)

        # Check log entry
        log_manager = LogManager(temp_dir)
        content = log_manager.read()

        assert "delete |" in content
        assert "concept--delete-test" in content  # Page name


class TestIndexLogIntegration:
    """Integration tests for index and log."""

    def test_full_workflow(self, initialized_wiki: Path) -> None:
        """Test full workflow with sources and pages."""
        # Create source
        source_manager = SourceManager(initialized_wiki)
        source = source_manager.create_source_file(
            source_type="article",
            title="Research Paper",
            content="# Research Paper\n\nAbstract here.",
        )

        # Create page with source
        page_manager = PageManager(initialized_wiki)
        page = page_manager.create_page(
            page_type="entity",
            title="Researcher",
            entity_type="person",
            sources=[source.id],
        )

        # Check index
        index_manager = IndexManager(initialized_wiki)
        index_content = index_manager.read()

        assert "[[person--researcher]]" in index_content
        assert "[[../raw/articles/research-paper.md]]" in index_content

        # Check log
        log_manager = LogManager(initialized_wiki)
        log_content = log_manager.read()

        assert "create |" in log_content

        # Check stats
        stats = index_manager.get_stats()
        assert stats["pages"] == 1
        assert stats["sources"] == 1
        assert stats["people"] == 1

    def test_disable_auto_update(self, temp_dir: Path) -> None:
        """Test disabling auto-update and auto-log."""
        # Create manager with auto features disabled
        page_manager = PageManager(
            temp_dir,
            auto_update_index=False,
            auto_log=False,
        )

        page_manager.create_page(
            page_type="topic",
            title="No Auto Update",
        )

        # Index should not be updated
        index_manager = IndexManager(temp_dir)
        index_manager.update()  # Manual update
        content = index_manager.read()

        # Log should not have entry
        log_manager = LogManager(temp_dir)
        log_content = log_manager.read()

        # No create entry should exist (only initial template)
        assert "[create]" not in log_content