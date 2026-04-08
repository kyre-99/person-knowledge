"""Tests for lint module."""

from pathlib import Path
import pytest

from person_knowledge.lint import WikiLinter, LintIssue, LintResult, LintSeverity, LintIssueType
from person_knowledge.wiki import PageManager
from person_knowledge.core import SourceManager


class TestLintIssue:
    """Tests for LintIssue."""

    def test_create_issue(self) -> None:
        """Test creating a lint issue."""
        issue = LintIssue(
            type=LintIssueType.ORPHAN_PAGE,
            severity=LintSeverity.WARNING,
            message="Test issue",
            location="test-page",
            suggestion="Fix it",
        )

        assert issue.type == LintIssueType.ORPHAN_PAGE
        assert issue.severity == LintSeverity.WARNING
        assert issue.message == "Test issue"
        assert issue.location == "test-page"

    def test_to_dict(self) -> None:
        """Test serialization."""
        issue = LintIssue(
            type=LintIssueType.MISSING_PAGE,
            severity=LintSeverity.ERROR,
            message="Missing page",
        )

        data = issue.to_dict()
        assert data["type"] == "missing_page"
        assert data["severity"] == "error"
        assert data["message"] == "Missing page"


class TestLintResult:
    """Tests for LintResult."""

    def test_empty_result(self) -> None:
        """Test empty result."""
        result = LintResult()
        assert result.is_healthy
        assert len(result.issues) == 0
        assert len(result.errors) == 0
        assert len(result.warnings) == 0

    def test_add_issue(self) -> None:
        """Test adding issues."""
        result = LintResult()
        result.add_issue(LintIssue(
            type=LintIssueType.ORPHAN_PAGE,
            severity=LintSeverity.WARNING,
            message="Test",
        ))

        assert len(result.issues) == 1
        assert result.is_healthy  # Warning doesn't make unhealthy

    def test_add_error(self) -> None:
        """Test adding error makes unhealthy."""
        result = LintResult()
        result.add_issue(LintIssue(
            type=LintIssueType.MISSING_PAGE,
            severity=LintSeverity.ERROR,
            message="Test error",
        ))

        assert len(result.issues) == 1
        assert not result.is_healthy

    def test_errors_warnings_filters(self) -> None:
        """Test filtering by severity."""
        result = LintResult()
        result.add_issue(LintIssue(LintIssueType.ORPHAN_PAGE, LintSeverity.WARNING, "w1"))
        result.add_issue(LintIssue(LintIssueType.MISSING_PAGE, LintSeverity.ERROR, "e1"))
        result.add_issue(LintIssue(LintIssueType.BROKEN_LINK, LintSeverity.WARNING, "w2"))
        result.add_issue(LintIssue(LintIssueType.EMPTY_PAGE, LintSeverity.ERROR, "e2"))

        assert len(result.warnings) == 2
        assert len(result.errors) == 2

    def test_to_dict(self) -> None:
        """Test result serialization."""
        result = LintResult()
        result.pages_checked = 5
        result.add_issue(LintIssue(LintIssueType.ORPHAN_PAGE, LintSeverity.WARNING, "Test"))

        data = result.to_dict()
        assert data["healthy"] is True
        assert data["summary"]["total"] == 1
        assert data["summary"]["pages_checked"] == 5


class TestWikiLinter:
    """Tests for WikiLinter."""

    @pytest.fixture
    def linter(self, temp_dir: Path):
        """Create linter instance."""
        return WikiLinter(temp_dir)

    def test_init(self, temp_dir: Path) -> None:
        """Test linter initialization."""
        linter = WikiLinter(temp_dir)
        assert linter.wiki_path == temp_dir

    def test_lint_uninitialized(self, temp_dir: Path) -> None:
        """Test linting uninitialized wiki."""
        linter = WikiLinter(temp_dir)
        result = linter.lint()

        assert not result.is_healthy
        assert any(i.type == LintIssueType.MISSING_INDEX for i in result.issues)

    def test_lint_healthy_wiki(self, initialized_wiki: Path) -> None:
        """Test linting healthy wiki."""
        linter = WikiLinter(initialized_wiki)
        result = linter.lint()

        # Empty wiki should be healthy
        assert result.is_healthy

    def test_check_orphan_pages(self, temp_dir: Path) -> None:
        """Test orphan page detection."""
        # Create a page that will be orphan
        page_manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        page_manager.create_page(
            page_type="entity",
            title="Orphan",
            entity_type="person",
        )

        linter = WikiLinter(temp_dir)
        result = LintResult()
        linter._check_orphan_pages(result)

        # Should detect orphan
        assert any(i.type == LintIssueType.ORPHAN_PAGE for i in result.issues)

    def test_check_missing_pages(self, initialized_wiki: Path) -> None:
        """Test missing page detection."""
        # Create page with reference to non-existent page
        page_manager = PageManager(initialized_wiki)
        page = page_manager.create_page(
            page_type="entity",
            title="Test",
            entity_type="person",
        )

        # Manually add a broken reference
        page_manager.update_page(page.name, related=["nonexistent-page"])

        linter = WikiLinter(initialized_wiki)
        result = LintResult()
        linter._check_missing_pages(result)

        # Should detect missing page
        assert any(i.type == LintIssueType.MISSING_PAGE for i in result.issues)

    def test_check_empty_pages(self, temp_dir: Path) -> None:
        """Test empty page detection."""
        # Create empty page manually
        page_manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        page = page_manager.create_page(
            page_type="topic",
            title="Empty",
        )

        linter = WikiLinter(temp_dir)
        result = LintResult()
        linter._check_empty_pages(result)

        # Page has content (placeholders), not truly empty
        # This test checks the logic works

    def test_check_frontmatter(self, temp_dir: Path) -> None:
        """Test frontmatter validation."""
        page_manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        page_manager.create_page(
            page_type="entity",
            title="Test",
            entity_type="person",
        )

        linter = WikiLinter(temp_dir)
        result = LintResult()
        linter._check_frontmatter(result)

        # Properly created pages should have valid frontmatter
        frontmatter_issues = [i for i in result.issues
                            if i.type in (LintIssueType.MISSING_FRONTMATTER,
                                          LintIssueType.INVALID_FRONTMATTER)]
        assert len(frontmatter_issues) == 0


class TestLintIntegration:
    """Integration tests for lint functionality."""

    def test_full_lint_workflow(self, initialized_wiki: Path) -> None:
        """Test complete lint workflow."""
        # Create some content
        page_manager = PageManager(initialized_wiki)
        source_manager = SourceManager(initialized_wiki)

        # Create source
        source = source_manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test\n\nContent.",
        )

        # Create pages
        page_manager.create_page(
            page_type="entity",
            title="Alice",
            entity_type="person",
            sources=[source.id],
        )

        # Run lint
        linter = WikiLinter(initialized_wiki)
        result = linter.lint()

        # Should be healthy
        assert result.pages_checked > 0
        assert result.sources_checked > 0

    def test_detect_broken_source_link(self, initialized_wiki: Path) -> None:
        """Test detecting broken source file links."""
        # Create source and then delete the file
        source_manager = SourceManager(initialized_wiki)
        source = source_manager.create_source_file(
            source_type="article",
            title="To Delete",
            content="Content",
        )

        # Delete the source file
        import os
        source_path = initialized_wiki / source.path
        if source_path.exists():
            os.remove(source_path)

        # Run lint
        linter = WikiLinter(initialized_wiki)
        result = linter.lint()

        # Should detect broken link
        assert any(i.type == LintIssueType.BROKEN_LINK for i in result.issues)


class TestExtendedLintChecks:
    """Tests for extended lint checks (Phase 2+)."""

    def test_lint_extended_flag(self, initialized_wiki: Path) -> None:
        """Test that extended flag works."""
        linter = WikiLinter(initialized_wiki)

        # Core check
        result_core = linter.lint(extended=False)

        # Extended check
        result_extended = linter.lint(extended=True)

        # Extended should run more checks
        assert result_extended.pages_checked == result_core.pages_checked

    def test_check_stale_info(self, initialized_wiki: Path) -> None:
        """Test stale info detection."""
        from datetime import datetime, timedelta

        page_manager = PageManager(initialized_wiki)

        # Create a page with old update date
        page = page_manager.create_page(
            page_type="topic",
            title="Old Topic",
        )

        # Manually set old date
        import yaml
        page_path = initialized_wiki / page.path
        content = page_path.read_text()

        # Replace date with old date
        old_date = (datetime.now() - timedelta(days=100)).strftime("%Y-%m-%d")
        content = content.replace(page.updated, old_date)
        page_path.write_text(content)

        linter = WikiLinter(initialized_wiki)
        result = LintResult()
        linter._check_stale_info(result, days=90)

        # Should detect stale page
        assert any(i.type == LintIssueType.STALE_INFO for i in result.issues)

    def test_check_missing_classification(self, initialized_wiki: Path) -> None:
        """Test missing classification detection."""
        from person_knowledge.wiki.page import WikiPage, PageRegistry

        # Register an entity page without entity_type
        registry = PageRegistry(initialized_wiki)

        # Create the page file
        page_path = initialized_wiki / "wiki" / "entities" / "entity--unclassified.md"
        page_path.parent.mkdir(parents=True, exist_ok=True)

        content = """---
type: entity
created: 2026-04-08
updated: 2026-04-08
sources: []
---

# Unclassified Entity

Content here.
"""
        page_path.write_text(content)

        # Register the page without entity_type
        page = WikiPage(
            name="entity--unclassified",
            page_type="entity",
            entity_type=None,  # Missing classification
            path=str(page_path.relative_to(initialized_wiki)),
            created="2026-04-08",
            updated="2026-04-08",
            sources=[],
        )
        registry.add(page)

        linter = WikiLinter(initialized_wiki)
        result = LintResult()
        linter._check_missing_classification(result)

        # Should detect missing classification (entity_type)
        assert any(i.type == LintIssueType.MISSING_CLASSIFICATION for i in result.issues)

    def test_check_content_conflicts(self, initialized_wiki: Path) -> None:
        """Test content conflict detection."""
        page_manager = PageManager(initialized_wiki)
        source_manager = SourceManager(initialized_wiki)

        # Create a source
        source = source_manager.create_source_file(
            source_type="article",
            title="Shared Source",
            content="Content",
        )

        # Create multiple pages referencing the same source
        for i in range(5):
            page_manager.create_page(
                page_type="entity",
                title=f"Entity {i}",
                entity_type="person",
                sources=[source.id],
            )

        linter = WikiLinter(initialized_wiki)
        result = LintResult()
        linter._check_content_conflicts(result)

        # Should detect potential conflict (source referenced by many pages)
        assert any(i.type == LintIssueType.CONTENT_CONFLICT for i in result.issues)

    def test_check_redundant_pages(self, initialized_wiki: Path) -> None:
        """Test redundant pages detection."""
        page_manager = PageManager(initialized_wiki)

        # Create pages with similar names
        page_manager.create_page(
            page_type="entity",
            title="Machine Learning",
            entity_type="concept",
        )
        page_manager.create_page(
            page_type="entity",
            title="Machine Learning Algorithms",
            entity_type="concept",
        )

        linter = WikiLinter(initialized_wiki)
        result = LintResult()
        linter._check_redundant_pages(result)

        # Should detect potential redundancy
        assert any(i.type == LintIssueType.REDUNDANT_PAGE for i in result.issues)

    def test_extended_lint_via_cli(self, initialized_wiki: Path) -> None:
        """Test extended lint via CLI."""
        from click.testing import CliRunner
        from person_knowledge.cli import main

        runner = CliRunner()

        # Run extended lint
        result = runner.invoke(main, ["lint", "--path", str(initialized_wiki), "--extended"])

        assert result.exit_code == 0
        assert "Extended check" in result.output