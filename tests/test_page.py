"""Tests for wiki page management."""

from pathlib import Path

from person_knowledge.core import WikiStorage, SourceManager
from person_knowledge.wiki import PageManager, WikiPage, PageRegistry


class TestPageRegistry:
    """Tests for PageRegistry."""

    def test_init(self, temp_dir: Path) -> None:
        """Test registry initialization."""
        registry = PageRegistry(temp_dir)
        assert registry.registry_path == temp_dir / ".wiki" / "pages.json"

    def test_add_page(self, temp_dir: Path) -> None:
        """Test adding a page to registry."""
        registry = PageRegistry(temp_dir)
        page = WikiPage(
            name="person--john-doe",
            page_type="entity",
            path="wiki/entities/person--john-doe.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=["src_001"],
            entity_type="person",
        )

        registry.add(page)
        assert len(registry._pages) == 1
        assert registry.get("person--john-doe") == page

    def test_update_page(self, temp_dir: Path) -> None:
        """Test updating a page."""
        registry = PageRegistry(temp_dir)
        page = WikiPage(
            name="topic--ai",
            page_type="topic",
            path="wiki/topics/topic--ai.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=["src_001"],
        )

        registry.add(page)

        # Update page
        page.sources = ["src_001", "src_002"]
        page.updated = "2026-04-09"
        registry.update(page)

        retrieved = registry.get("topic--ai")
        assert retrieved.sources == ["src_001", "src_002"]
        assert retrieved.updated == "2026-04-09"

    def test_list_pages(self, temp_dir: Path) -> None:
        """Test listing pages."""
        registry = PageRegistry(temp_dir)

        pages = [
            WikiPage(
                name="person--alice",
                page_type="entity",
                path="wiki/entities/person--alice.md",
                created="2026-04-08",
                updated="2026-04-08",
                sources=[],
                entity_type="person",
            ),
            WikiPage(
                name="topic--ml",
                page_type="topic",
                path="wiki/topics/topic--ml.md",
                created="2026-04-08",
                updated="2026-04-08",
                sources=[],
            ),
        ]

        for p in pages:
            registry.add(p)

        all_pages = registry.list()
        assert len(all_pages) == 2

        entities = registry.list(page_type="entity")
        assert len(entities) == 1

        topics = registry.list(page_type="topic")
        assert len(topics) == 1

    def test_delete_page(self, temp_dir: Path) -> None:
        """Test deleting a page."""
        registry = PageRegistry(temp_dir)
        page = WikiPage(
            name="person--bob",
            page_type="entity",
            path="wiki/entities/person--bob.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=[],
            entity_type="person",
        )

        registry.add(page)
        assert len(registry.list()) == 1

        registry.delete("person--bob")
        assert len(registry.list()) == 0

    def test_persistence(self, temp_dir: Path) -> None:
        """Test registry persistence."""
        registry = PageRegistry(temp_dir)
        page = WikiPage(
            name="concept--test",
            page_type="entity",
            path="wiki/entities/concept--test.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=["src_001"],
            entity_type="concept",
        )

        registry.add(page)

        # Create new registry instance
        new_registry = PageRegistry(temp_dir)
        new_registry.load()

        retrieved = new_registry.get("concept--test")
        assert retrieved is not None
        assert retrieved.sources == ["src_001"]


class TestPageManager:
    """Tests for PageManager."""

    def test_init(self, temp_dir: Path) -> None:
        """Test manager initialization."""
        manager = PageManager(temp_dir)
        assert manager.wiki_path == temp_dir
        assert manager.wiki_content_path == temp_dir / "wiki"

    def test_slugify(self, temp_dir: Path) -> None:
        """Test slugify function."""
        manager = PageManager(temp_dir)

        assert manager.slugify("John Doe") == "john-doe"
        assert manager.slugify("Machine Learning") == "machine-learning"
        assert manager.slugify("AI Research!") == "ai-research"

    def test_page_name(self, temp_dir: Path) -> None:
        """Test page name generation."""
        manager = PageManager(temp_dir)

        # Entity with prefix
        assert manager.page_name("entity", "John Doe", "person") == "person--john-doe"
        assert manager.page_name("entity", "Machine Learning", "concept") == "concept--machine-learning"

        # Topic with prefix
        assert manager.page_name("topic", "AI Research") == "topic--ai-research"

        # Comparison with prefix
        assert manager.page_name("comparison", "Alice vs Bob") == "comparison--alice-vs-bob"

    def test_create_entity_page(self, temp_dir: Path) -> None:
        """Test creating an entity page."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="entity",
            title="John Doe",
            entity_type="person",
            sources=["src_001"],
        )

        assert page.name == "person--john-doe"
        assert page.page_type == "entity"
        assert page.entity_type == "person"
        assert "src_001" in page.sources

        # Check file exists
        file_path = temp_dir / page.path
        assert file_path.exists()

        # Check content
        content = file_path.read_text()
        assert "---" in content  # Frontmatter
        assert "# John Doe" in content
        assert "Person" in content

    def test_create_topic_page(self, temp_dir: Path) -> None:
        """Test creating a topic page."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="topic",
            title="Machine Learning",
        )

        assert page.name == "topic--machine-learning"
        assert page.page_type == "topic"

        # Check file exists
        file_path = temp_dir / page.path
        assert file_path.exists()

        content = file_path.read_text()
        assert "# Machine Learning" in content
        assert "Topic" in content

    def test_create_comparison_page(self, temp_dir: Path) -> None:
        """Test creating a comparison page."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="comparison",
            title="Alice vs Bob",
        )

        assert page.name == "comparison--alice-vs-bob"
        assert page.page_type == "comparison"

    def test_create_page_invalid_type(self, temp_dir: Path) -> None:
        """Test creating page with invalid type."""
        manager = PageManager(temp_dir)

        try:
            manager.create_page(page_type="invalid", title="Test")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid page type" in str(e)

    def test_create_entity_missing_type(self, temp_dir: Path) -> None:
        """Test creating entity without entity_type."""
        manager = PageManager(temp_dir)

        try:
            manager.create_page(page_type="entity", title="Test")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid entity type" in str(e)

    def test_update_page_sources(self, temp_dir: Path) -> None:
        """Test updating page with new sources."""
        manager = PageManager(temp_dir)

        # Create page
        page = manager.create_page(
            page_type="entity",
            title="Alice",
            entity_type="person",
            sources=["src_001"],
        )

        # Update page
        updated = manager.update_page(page.name, sources=["src_002"])

        assert len(updated.sources) == 2
        assert "src_001" in updated.sources
        assert "src_002" in updated.sources

        # Check file updated
        content = manager.read_page(page.name)
        assert content is not None
        assert "src_002" in content

    def test_update_page_related(self, temp_dir: Path) -> None:
        """Test updating page with related pages."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="entity",
            title="Bob",
            entity_type="person",
        )

        updated = manager.update_page(page.name, related=["topic--ml"])

        assert "topic--ml" in updated.related

    def test_update_nonexistent_page(self, temp_dir: Path) -> None:
        """Test updating page that doesn't exist."""
        manager = PageManager(temp_dir)

        try:
            manager.update_page("nonexistent")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Page not found" in str(e)

    def test_read_page(self, temp_dir: Path) -> None:
        """Test reading page content."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="topic",
            title="Test Topic",
        )

        content = manager.read_page(page.name)
        assert content is not None
        assert "# Test Topic" in content

    def test_obsidian_link(self, temp_dir: Path) -> None:
        """Test Obsidian link generation."""
        manager = PageManager(temp_dir)

        link = manager.obsidian_link("person--john-doe")
        assert link == "[[person--john-doe]]"

    def test_page_with_sources_integration(self, initialized_wiki: Path) -> None:
        """Test creating page with actual sources."""
        # Create a source first
        source_manager = SourceManager(initialized_wiki)
        source = source_manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test Article\n\nContent here.",
        )

        # Create page with source
        page_manager = PageManager(initialized_wiki)
        page = page_manager.create_page(
            page_type="entity",
            title="Test Person",
            entity_type="person",
            sources=[source.id],
        )

        # Check source link in page
        content = page_manager.read_page(page.name)
        assert content is not None
        # Source link should reference the article
        assert "[[../raw/articles/test-article.md]]" in content

    def test_delete_page(self, temp_dir: Path) -> None:
        """Test deleting a page."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="topic",
            title="To Delete",
        )

        # Verify page exists
        assert manager.get_page(page.name) is not None
        file_path = temp_dir / page.path
        assert file_path.exists()

        # Delete page
        result = manager.delete_page(page.name)
        assert result is True

        # Verify deleted
        assert manager.get_page(page.name) is None
        assert not file_path.exists()


class TestWikiPageDataclass:
    """Tests for WikiPage dataclass."""

    def test_wiki_page_creation(self) -> None:
        """Test WikiPage creation."""
        page = WikiPage(
            name="test-page",
            page_type="topic",
            path="wiki/topics/test-page.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=["src_001"],
        )

        assert page.name == "test-page"
        assert page.page_type == "topic"
        assert page.entity_type is None
        assert page.sources == ["src_001"]
        assert page.related == []  # Default

    def test_wiki_page_to_dict(self) -> None:
        """Test WikiPage serialization."""
        page = WikiPage(
            name="entity--test",
            page_type="entity",
            path="wiki/entities/entity--test.md",
            created="2026-04-08",
            updated="2026-04-08",
            sources=["src_001", "src_002"],
            entity_type="person",
            related=["topic--ml"],
        )

        data = page.to_dict()
        assert data["name"] == "entity--test"
        assert data["entity_type"] == "person"
        assert data["sources"] == ["src_001", "src_002"]
        assert data["related"] == ["topic--ml"]


class TestPageFrontmatter:
    """Tests for page frontmatter parsing and generation."""

    def test_frontmatter_in_created_page(self, temp_dir: Path) -> None:
        """Test frontmatter is correctly generated."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="entity",
            title="Test Entity",
            entity_type="concept",
            sources=["src_001", "src_002"],
        )

        content = manager.read_page(page.name)
        assert content is not None

        # Parse frontmatter
        fm, body = manager._parse_frontmatter(content)

        assert fm["type"] == "entity"
        assert fm["entity_type"] == "concept"
        assert fm["sources"] == ["src_001", "src_002"]
        assert "created" in fm
        assert "updated" in fm

    def test_body_content_structure(self, temp_dir: Path) -> None:
        """Test body content has expected sections."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="entity",
            title="Test Person",
            entity_type="person",
            sources=["src_001"],  # Add source so Sources section appears
        )

        content = manager.read_page(page.name)
        assert content is not None

        fm, body = manager._parse_frontmatter(content)

        assert "# Test Person" in body
        assert "## Summary" in body
        assert "## Key Points" in body
        assert "## Sources" in body  # Only present when sources exist
        assert "## Related" in body
        assert "[[index]]" in body  # Navigation link

    def test_body_content_without_sources(self, temp_dir: Path) -> None:
        """Test body content without sources."""
        manager = PageManager(temp_dir)

        page = manager.create_page(
            page_type="entity",
            title="No Sources",
            entity_type="person",
        )

        content = manager.read_page(page.name)
        assert content is not None

        fm, body = manager._parse_frontmatter(content)

        assert "# No Sources" in body
        assert "## Summary" in body
        assert "## Key Points" in body
        assert "## Sources" not in body  # Not present when no sources
        assert "## Related" in body