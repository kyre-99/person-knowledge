"""Tests for CLI commands."""

import json
from pathlib import Path
from click.testing import CliRunner

from person_knowledge.cli import main


class TestCLIInit:
    """Tests for wiki init command."""

    def test_init_creates_wiki_structure(self, temp_dir: Path) -> None:
        """Test init creates complete wiki structure."""
        runner = CliRunner()
        wiki_path = temp_dir / "mywiki"

        result = runner.invoke(main, ["init", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "Wiki initialized" in result.output

        # Verify structure
        assert wiki_path.exists()
        assert (wiki_path / "raw" / "articles").exists()
        assert (wiki_path / "wiki" / "entities").exists()
        assert (wiki_path / ".wiki" / "cache").exists()
        assert (wiki_path / "CLAUDE.md").exists()

    def test_init_existing_initialized_wiki(self, temp_dir: Path) -> None:
        """Test init on already initialized wiki."""
        runner = CliRunner()
        wiki_path = temp_dir / "existing"

        # First init
        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Second init
        result = runner.invoke(main, ["init", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "already initialized" in result.output

    def test_init_default_path(self, temp_dir: Path) -> None:
        """Test init with default path."""
        runner = CliRunner()

        # Change to temp dir for default path test
        import os
        original_dir = os.getcwd()
        os.chdir(temp_dir)

        result = runner.invoke(main, ["init"])

        os.chdir(original_dir)

        assert result.exit_code == 0
        assert (temp_dir / "wiki").exists()


class TestCLIStatus:
    """Tests for wiki status command."""

    def test_status_empty_wiki(self, temp_dir: Path) -> None:
        """Test status on empty wiki."""
        runner = CliRunner()
        wiki_path = temp_dir / "empty"

        # Init first
        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Check status
        result = runner.invoke(main, ["status", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "Sources:     0" in result.output
        assert "Pages:       0" in result.output

    def test_status_uninitialized_wiki(self, temp_dir: Path) -> None:
        """Test status on uninitialized directory."""
        runner = CliRunner()
        wiki_path = temp_dir / "uninitialized"
        wiki_path.mkdir()

        result = runner.invoke(main, ["status", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "not initialized" in result.output

    def test_status_with_sources(self, temp_dir: Path) -> None:
        """Test status with sources."""
        runner = CliRunner()
        wiki_path = temp_dir / "with_sources"

        # Init
        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Add sources manually
        sources_path = wiki_path / "raw" / "sources.json"
        sources_data = {"sources": [
            {"id": "src_001", "title": "Article"},
        ]}
        sources_path.write_text(json.dumps(sources_data))

        # Check status
        result = runner.invoke(main, ["status", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "Sources:     1" in result.output


class TestCLISources:
    """Tests for sources commands."""

    def test_sources_list_empty(self, temp_dir: Path) -> None:
        """Test sources list on empty wiki."""
        runner = CliRunner()
        wiki_path = temp_dir / "empty"

        runner.invoke(main, ["init", "--path", str(wiki_path)])
        result = runner.invoke(main, ["sources", "list", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "No sources found" in result.output

    def test_sources_list_with_sources(self, temp_dir: Path) -> None:
        """Test sources list with sources."""
        runner = CliRunner()
        wiki_path = temp_dir / "with_sources"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Add sources using SourceManager for complete data
        from person_knowledge.core import SourceManager
        manager = SourceManager(wiki_path)
        manager.create_source_file(
            source_type="article",
            title="First Article",
            content="# First Article",
        )
        manager.create_source_file(
            source_type="paper",
            title="Research Paper",
            content="# Research Paper",
        )

        result = runner.invoke(main, ["sources", "list", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "src_001" in result.output
        assert "src_002" in result.output

    def test_sources_list_filter_by_type(self, temp_dir: Path) -> None:
        """Test sources list with type filter."""
        runner = CliRunner()
        wiki_path = temp_dir / "filtered"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Add sources using SourceManager
        from person_knowledge.core import SourceManager
        manager = SourceManager(wiki_path)
        manager.create_source_file(
            source_type="article",
            title="Article",
            content="# Article",
        )
        manager.create_source_file(
            source_type="paper",
            title="Paper",
            content="# Paper",
        )

        result = runner.invoke(main, ["sources", "list", "--path", str(wiki_path), "--type", "article"])

        assert result.exit_code == 0
        assert "src_001" in result.output
        assert "src_002" not in result.output

    def test_source_show_existing(self, temp_dir: Path) -> None:
        """Test source show for existing source."""
        runner = CliRunner()
        wiki_path = temp_dir / "show"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Add source using SourceManager
        from person_knowledge.core import SourceManager
        manager = SourceManager(wiki_path)
        source = manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test Content",
        )

        result = runner.invoke(main, ["sources", "show", source.id, "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "Test Article" in result.output
        assert "Content preview" in result.output

    def test_source_show_not_found(self, temp_dir: Path) -> None:
        """Test source show for non-existent source."""
        runner = CliRunner()
        wiki_path = temp_dir / "show"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        result = runner.invoke(main, ["sources", "show", "nonexistent", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "not found" in result.output


class TestCLIPages:
    """Tests for pages commands."""

    def test_pages_list_empty(self, temp_dir: Path) -> None:
        """Test pages list on empty wiki."""
        runner = CliRunner()
        wiki_path = temp_dir / "empty"

        runner.invoke(main, ["init", "--path", str(wiki_path)])
        result = runner.invoke(main, ["pages", "list", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "No pages found" in result.output

    def test_pages_list_with_pages(self, temp_dir: Path) -> None:
        """Test pages list with pages."""
        runner = CliRunner()
        wiki_path = temp_dir / "with_pages"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Create pages
        (wiki_path / "wiki" / "entities" / "person--john.md").write_text("# John")
        (wiki_path / "wiki" / "topics" / "topic--ai.md").write_text("# AI")

        result = runner.invoke(main, ["pages", "list", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "person--john" in result.output
        assert "topic--ai" in result.output

    def test_pages_list_filter_by_type(self, temp_dir: Path) -> None:
        """Test pages list with type filter."""
        runner = CliRunner()
        wiki_path = temp_dir / "filtered"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Create pages
        (wiki_path / "wiki" / "entities" / "person--john.md").write_text("# John")
        (wiki_path / "wiki" / "topics" / "topic--ai.md").write_text("# AI")

        result = runner.invoke(main, ["pages", "list", "--path", str(wiki_path), "--type", "entity"])

        assert result.exit_code == 0
        assert "person--john" in result.output
        assert "topic--ai" not in result.output

    def test_page_show_existing(self, temp_dir: Path) -> None:
        """Test page show for existing page."""
        runner = CliRunner()
        wiki_path = temp_dir / "show"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        # Create page
        (wiki_path / "wiki" / "entities" / "person--john.md").write_text("# John Doe\n\nA person.")

        result = runner.invoke(main, ["pages", "show", "person--john", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "John Doe" in result.output

    def test_page_show_not_found(self, temp_dir: Path) -> None:
        """Test page show for non-existent page."""
        runner = CliRunner()
        wiki_path = temp_dir / "show"

        runner.invoke(main, ["init", "--path", str(wiki_path)])

        result = runner.invoke(main, ["pages", "show", "nonexistent", "--path", str(wiki_path)])

        assert result.exit_code == 0
        assert "not found" in result.output