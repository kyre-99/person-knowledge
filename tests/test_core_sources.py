"""Tests for Source management modules."""

import json
from pathlib import Path

from person_knowledge.core.sources import Source, SourceRegistry, SourceManager


class TestSource:
    """Tests for Source dataclass."""

    def test_source_creation(self) -> None:
        """Test Source object creation."""
        source = Source(
            id="src_001",
            source_type="article",
            title="Test Article",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
        )

        assert source.id == "src_001"
        assert source.source_type == "article"
        assert source.title == "Test Article"
        assert source.tags == []  # Default empty list

    def test_source_with_tags(self) -> None:
        """Test Source with tags."""
        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
            tags=["ai", "ml"],
        )

        assert source.tags == ["ai", "ml"]

    def test_source_to_dict(self) -> None:
        """Test Source serialization."""
        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
            tags=["test"],
        )

        data = source.to_dict()
        assert data["id"] == "src_001"
        assert data["tags"] == ["test"]


class TestSourceRegistry:
    """Tests for SourceRegistry."""

    def test_load_empty_registry(self, wiki_dir: Path) -> None:
        """Test loading empty registry."""
        registry = SourceRegistry(wiki_dir)
        sources = registry.load()

        assert sources == []

    def test_add_source(self, wiki_dir: Path) -> None:
        """Test adding source to registry."""
        registry = SourceRegistry(wiki_dir)
        registry.load()

        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
        )
        registry.add(source)

        # Verify saved
        registry_path = wiki_dir / "raw" / "sources.json"
        data = json.loads(registry_path.read_text())
        assert len(data["sources"]) == 1
        assert data["sources"][0]["id"] == "src_001"

    def test_get_source_by_id(self, wiki_dir: Path) -> None:
        """Test getting source by ID."""
        registry = SourceRegistry(wiki_dir)
        registry.load()

        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
        )
        registry.add(source)

        found = registry.get("src_001")
        assert found is not None
        assert found.title == "Test"

        not_found = registry.get("src_999")
        assert not_found is None

    def test_get_source_by_sha256(self, wiki_dir: Path) -> None:
        """Test getting source by SHA256."""
        registry = SourceRegistry(wiki_dir)
        registry.load()

        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
        )
        registry.add(source)

        found = registry.get_by_sha256("abc123")
        assert found is not None

        not_found = registry.get_by_sha256("wrong_hash")
        assert not_found is None

    def test_list_sources_with_filter(self, wiki_dir: Path) -> None:
        """Test listing sources with type filter."""
        registry = SourceRegistry(wiki_dir)
        registry.load()

        # Add multiple sources
        for i, (stype, title) in enumerate([
            ("article", "Article 1"),
            ("paper", "Paper 1"),
            ("article", "Article 2"),
        ]):
            source = Source(
                id=f"src_{i+1:03d}",
                source_type=stype,
                title=title,
                path=f"raw/{stype}/{title.lower()}.md",
                captured_at="2026-04-08",
                sha256=f"hash{i}",
            )
            registry.add(source)

        articles = registry.list(source_type="article")
        assert len(articles) == 2

        papers = registry.list(source_type="paper")
        assert len(papers) == 1

        all_sources = registry.list()
        assert len(all_sources) == 3

    def test_next_id(self, wiki_dir: Path) -> None:
        """Test ID generation."""
        registry = SourceRegistry(wiki_dir)
        registry.load()

        assert registry.next_id() == "src_001"

        # Add a source
        source = Source(
            id="src_001",
            source_type="article",
            title="Test",
            path="raw/articles/test.md",
            captured_at="2026-04-08",
            sha256="abc123",
        )
        registry.add(source)

        assert registry.next_id() == "src_002"


class TestSourceManager:
    """Tests for SourceManager."""

    def test_calculate_sha256(self, wiki_dir: Path) -> None:
        """Test SHA256 calculation."""
        manager = SourceManager(wiki_dir)

        hash1 = manager.calculate_sha256("test content")
        hash2 = manager.calculate_sha256("test content")
        hash3 = manager.calculate_sha256("different content")

        assert hash1 == hash2  # Same content = same hash
        assert hash1 != hash3  # Different content = different hash

    def test_slugify(self, wiki_dir: Path) -> None:
        """Test slugify function."""
        manager = SourceManager(wiki_dir)

        assert manager.slugify("Hello World") == "hello-world"
        assert manager.slugify("Test Article!") == "test-article"
        assert manager.slugify("A Very Long Title That Should Be Truncated") == "a-very-long-title-that-should-be-truncated"

    def test_create_source_file(self, wiki_dir: Path) -> None:
        """Test creating source file."""
        manager = SourceManager(wiki_dir)

        source = manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test Article\n\nThis is test content.",
            source_url="https://example.com",
        )

        assert source.id == "src_001"
        assert source.source_type == "article"
        assert source.title == "Test Article"

        # Verify file exists
        file_path = wiki_dir / source.path
        assert file_path.exists()

        # Verify content
        content = file_path.read_text()
        assert "---" in content  # Has frontmatter
        assert "Test Article" in content

    def test_create_source_file_duplicate(self, wiki_dir: Path) -> None:
        """Test creating duplicate source file."""
        manager = SourceManager(wiki_dir)

        content = "# Test\n\nSame content"
        sha256 = manager.calculate_sha256(content)

        source1 = manager.create_source_file(
            source_type="article",
            title="First Article",
            content=content,
        )

        # Try to add same content again
        source2 = manager.create_source_file(
            source_type="article",
            title="Second Article",
            content=content,  # Same content
        )

        # Should return existing source, not create new one
        assert source2.id == source1.id
        assert manager.registry.count() == 1

    def test_read_source(self, wiki_dir: Path) -> None:
        """Test reading source content."""
        manager = SourceManager(wiki_dir)

        source = manager.create_source_file(
            source_type="note",
            title="My Note",
            content="# My Note\n\nNote content here.",
        )

        content = manager.read_source(source.id)
        assert content is not None
        assert "My Note" in content
        assert "Note content" in content

        # Test reading non-existent source
        content = manager.read_source("nonexistent")
        assert content is None

    def test_parse_frontmatter(self, wiki_dir: Path) -> None:
        """Test parsing frontmatter."""
        manager = SourceManager(wiki_dir)

        content = """---
title: Test Article
source_type: article
captured_at: 2026-04-08
---

# Test Article

Content here."""

        fm = manager.parse_frontmatter(content)
        assert fm["title"] == "Test Article"
        assert fm["source_type"] == "article"

        # Test without frontmatter
        fm = manager.parse_frontmatter("# Just content")
        assert fm == {}

    def test_add_existing_file(self, wiki_dir: Path, temp_dir: Path) -> None:
        """Test adding existing file."""
        # Create a test file outside wiki
        test_file = temp_dir / "external_doc.md"
        test_file.write_text("# External Doc\n\nDocumentation content.")

        manager = SourceManager(wiki_dir)
        source = manager.add_existing_file(
            file_path=test_file,
            source_type="docs",
        )

        assert source.source_type == "docs"
        assert source.title == "External Doc"

        # Verify file copied to wiki
        wiki_file = wiki_dir / source.path
        assert wiki_file.exists()
        assert "External Doc" in wiki_file.read_text()