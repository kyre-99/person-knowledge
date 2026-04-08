"""Wiki health validator and lint checks."""

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from ..core import WikiStorage
from ..wiki import PageManager, IndexManager, KnowledgeGraph


class LintSeverity(str, Enum):
    """Severity levels for lint issues."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class LintIssueType(str, Enum):
    """Types of lint issues."""
    ORPHAN_PAGE = "orphan_page"
    MISSING_PAGE = "missing_page"
    BROKEN_LINK = "broken_link"
    EMPTY_PAGE = "empty_page"
    MISSING_FRONTMATTER = "missing_frontmatter"
    INVALID_FRONTMATTER = "invalid_frontmatter"
    DUPLICATE_ID = "duplicate_id"
    MISSING_INDEX = "missing_index"
    # Extended lint types (Phase 2+)
    STALE_INFO = "stale_info"  # Page not updated for N days
    CONTENT_CONFLICT = "content_conflict"  # Conflicting information across sources
    MISSING_CLASSIFICATION = "missing_classification"  # Entity missing entity_type
    REDUNDANT_PAGE = "redundant_page"  # Similar content across pages


@dataclass
class LintIssue:
    """Represents a single lint issue."""
    type: LintIssueType
    severity: LintSeverity
    message: str
    location: Optional[str] = None
    suggestion: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type.value,
            "severity": self.severity.value,
            "message": self.message,
            "location": self.location,
            "suggestion": self.suggestion,
        }


@dataclass
class LintResult:
    """Result of lint checks."""
    issues: list[LintIssue] = field(default_factory=list)
    pages_checked: int = 0
    sources_checked: int = 0

    @property
    def errors(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == LintSeverity.ERROR]

    @property
    def warnings(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == LintSeverity.WARNING]

    @property
    def is_healthy(self) -> bool:
        return len(self.errors) == 0

    def add_issue(self, issue: LintIssue) -> None:
        self.issues.append(issue)

    def to_dict(self) -> dict[str, Any]:
        return {
            "healthy": self.is_healthy,
            "issues": [i.to_dict() for i in self.issues],
            "summary": {
                "total": len(self.issues),
                "errors": len(self.errors),
                "warnings": len(self.warnings),
                "pages_checked": self.pages_checked,
                "sources_checked": self.sources_checked,
            }
        }


class WikiLinter:
    """Performs health checks on wiki."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.storage = WikiStorage(wiki_path)
        self.page_manager = PageManager(wiki_path, auto_update_index=False, auto_log=False)
        self.index_manager = IndexManager(wiki_path)
        self.graph = KnowledgeGraph(wiki_path)

    def lint(self, extended: bool = False, stale_days: int = 90) -> LintResult:
        """Run lint checks.

        Args:
            extended: Run extended checks (stale info, conflicts, etc.)
            stale_days: Days threshold for stale info check (default: 90)
        """
        result = LintResult()

        if not self.storage.is_initialized():
            result.add_issue(LintIssue(
                type=LintIssueType.MISSING_INDEX,
                severity=LintSeverity.ERROR,
                message="Wiki not initialized",
                suggestion="Run 'wiki init' to initialize the wiki",
            ))
            return result

        # Run core checks
        self._check_orphan_pages(result)
        self._check_missing_pages(result)
        self._check_broken_links(result)
        self._check_empty_pages(result)
        self._check_frontmatter(result)

        # Run extended checks if requested
        if extended:
            self._check_stale_info(result, stale_days)
            self._check_missing_classification(result)
            self._check_content_conflicts(result)
            self._check_redundant_pages(result)

        # Update counts
        result.pages_checked = len(self.page_manager.list_pages())
        result.sources_checked = self.storage.count_sources()

        return result

    def _check_orphan_pages(self, result: LintResult) -> None:
        """Check for orphan pages (no incoming links)."""
        try:
            self.graph.build()
            orphans = self.graph.get_orphans()

            for page_name in orphans:
                # Skip source nodes
                if page_name.startswith("source:"):
                    continue

                result.add_issue(LintIssue(
                    type=LintIssueType.ORPHAN_PAGE,
                    severity=LintSeverity.WARNING,
                    message=f"Page has no incoming links: {page_name}",
                    location=page_name,
                    suggestion=f"Consider linking to {page_name} from related pages",
                ))
        except ImportError:
            # NetworkX not available, skip graph checks
            pass

    def _check_missing_pages(self, result: LintResult) -> None:
        """Check for referenced pages that don't exist."""
        pages = self.page_manager.list_pages()
        existing_names = {p.name for p in pages}

        for page in pages:
            # Check related pages
            for related_name in (page.related or []):
                if related_name not in existing_names:
                    result.add_issue(LintIssue(
                        type=LintIssueType.MISSING_PAGE,
                        severity=LintSeverity.ERROR,
                        message=f"Referenced page does not exist: {related_name}",
                        location=page.name,
                        suggestion=f"Create page {related_name} or remove the reference",
                    ))

            # Check Obsidian links in content
            content = self.page_manager.read_page(page.name)
            if content:
                self._check_content_links(content, page.name, existing_names, result)

    def _check_content_links(
        self,
        content: str,
        page_name: str,
        existing_names: set[str],
        result: LintResult,
    ) -> None:
        """Check for broken Obsidian links in content."""
        # Find all [[link]] patterns
        link_pattern = r'\[\[([^\]]+)\]\]'
        matches = re.findall(link_pattern, content)

        for link in matches:
            # Extract link target (before | if alias)
            target = link.split("|")[0].strip()

            # Skip special links
            if target.startswith("../") or target.startswith("/"):
                # These are file links, check if file exists
                if not self._check_file_link(target):
                    result.add_issue(LintIssue(
                        type=LintIssueType.BROKEN_LINK,
                        severity=LintSeverity.WARNING,
                        message=f"Broken file link: [[{target}]]",
                        location=page_name,
                        suggestion=f"Verify file exists: {target}",
                    ))
            elif target not in existing_names and not target.startswith("index"):
                # Wiki link to non-existent page
                result.add_issue(LintIssue(
                    type=LintIssueType.MISSING_PAGE,
                    severity=LintSeverity.WARNING,
                    message=f"Link to non-existent page: [[{target}]]",
                    location=page_name,
                    suggestion=f"Create page {target} or fix the link",
                ))

    def _check_file_link(self, target: str) -> bool:
        """Check if a file link target exists."""
        # Remove ../ prefix
        clean_path = target.lstrip("./")
        file_path = self.wiki_path / clean_path
        return file_path.exists()

    def _check_broken_links(self, result: LintResult) -> None:
        """Check for broken links to sources."""
        # Check if source files exist
        from ..core import SourceManager
        source_manager = SourceManager(self.wiki_path)
        sources = source_manager.registry.list()

        for source in sources:
            file_path = self.wiki_path / source.path
            if not file_path.exists():
                result.add_issue(LintIssue(
                    type=LintIssueType.BROKEN_LINK,
                    severity=LintSeverity.ERROR,
                    message=f"Source file missing: {source.path}",
                    location=source.id,
                    suggestion=f"Restore file or remove source from registry",
                ))

    def _check_empty_pages(self, result: LintResult) -> None:
        """Check for pages with no content."""
        pages = self.page_manager.list_pages()

        for page in pages:
            content = self.page_manager.read_page(page.name)
            if not content:
                result.add_issue(LintIssue(
                    type=LintIssueType.EMPTY_PAGE,
                    severity=LintSeverity.WARNING,
                    message=f"Page is empty: {page.name}",
                    location=page.name,
                    suggestion="Add content or delete the page",
                ))
                continue

            # Check if only has frontmatter
            fm, body = self.page_manager._parse_frontmatter(content)
            if not body.strip():
                result.add_issue(LintIssue(
                    type=LintIssueType.EMPTY_PAGE,
                    severity=LintSeverity.WARNING,
                    message=f"Page has no content (only frontmatter): {page.name}",
                    location=page.name,
                    suggestion="Add content to the page",
                ))

    def _check_frontmatter(self, result: LintResult) -> None:
        """Check for missing or invalid frontmatter."""
        pages = self.page_manager.list_pages()

        for page in pages:
            content = self.page_manager.read_page(page.name)
            if not content:
                continue

            # Check for frontmatter
            if not content.startswith("---"):
                result.add_issue(LintIssue(
                    type=LintIssueType.MISSING_FRONTMATTER,
                    severity=LintSeverity.WARNING,
                    message=f"Page missing frontmatter: {page.name}",
                    location=page.name,
                    suggestion="Add YAML frontmatter to the page",
                ))
                continue

            # Parse frontmatter
            try:
                import yaml
                fm, _ = self.page_manager._parse_frontmatter(content)

                # Check required fields
                required = ["type", "created", "updated"]
                for field in required:
                    if field not in fm:
                        result.add_issue(LintIssue(
                            type=LintIssueType.INVALID_FRONTMATTER,
                            severity=LintSeverity.WARNING,
                            message=f"Missing frontmatter field '{field}': {page.name}",
                            location=page.name,
                            suggestion=f"Add '{field}' to frontmatter",
                        ))
            except Exception:
                result.add_issue(LintIssue(
                    type=LintIssueType.INVALID_FRONTMATTER,
                    severity=LintSeverity.ERROR,
                    message=f"Invalid YAML frontmatter: {page.name}",
                    location=page.name,
                    suggestion="Fix YAML syntax in frontmatter",
                ))

    # ========================================
    # Extended Lint Checks (Phase 2+)
    # ========================================

    def _check_stale_info(self, result: LintResult, days: int) -> None:
        """Check for pages that haven't been updated in a while.

        Args:
            result: LintResult to add issues to
            days: Number of days after which a page is considered stale
        """
        from datetime import datetime, timedelta

        threshold = datetime.now() - timedelta(days=days)
        pages = self.page_manager.list_pages()

        for page in pages:
            try:
                # Check updated date from frontmatter
                content = self.page_manager.read_page(page.name)
                if content:
                    fm, _ = self.page_manager._parse_frontmatter(content)
                    updated_str = fm.get("updated")

                    if updated_str:
                        updated = datetime.strptime(updated_str, "%Y-%m-%d")
                        if updated < threshold:
                            result.add_issue(LintIssue(
                                type=LintIssueType.STALE_INFO,
                                severity=LintSeverity.INFO,
                                message=f"Page not updated for {days}+ days: {page.name} (last: {updated_str})",
                                location=page.name,
                                suggestion=f"Review and update content if needed",
                            ))
            except Exception:
                # Skip if date parsing fails
                pass

    def _check_missing_classification(self, result: LintResult) -> None:
        """Check for entity pages missing entity_type classification."""
        pages = self.page_manager.list_pages()

        for page in pages:
            # Only check entity pages
            if page.page_type != "entity":
                continue

            # Check if entity_type is set
            if not page.entity_type:
                result.add_issue(LintIssue(
                    type=LintIssueType.MISSING_CLASSIFICATION,
                    severity=LintSeverity.WARNING,
                    message=f"Entity page missing classification: {page.name}",
                    location=page.name,
                    suggestion="Set entity_type to person, concept, org, or place",
                ))

    def _check_content_conflicts(self, result: LintResult) -> None:
        """Check for conflicting information across sources.

        This is a placeholder implementation that checks for
        obvious conflicts in structured data.
        """
        # This would require sophisticated NLP to detect actual conflicts
        # For now, we check for duplicate sources across pages
        # which might indicate conflicting coverage
        pages = self.page_manager.list_pages()
        source_to_pages: dict[str, list[str]] = {}

        for page in pages:
            for source_id in page.sources:
                if source_id not in source_to_pages:
                    source_to_pages[source_id] = []
                source_to_pages[source_id].append(page.name)

        # Sources referenced by many different entities might need review
        for source_id, page_names in source_to_pages.items():
            if len(page_names) > 3:  # Threshold for potential conflict
                result.add_issue(LintIssue(
                    type=LintIssueType.CONTENT_CONFLICT,
                    severity=LintSeverity.INFO,
                    message=f"Source {source_id} referenced by {len(page_names)} pages - potential information overlap",
                    location=source_id,
                    suggestion="Review if pages have conflicting or complementary information",
                ))

    def _check_redundant_pages(self, result: LintResult) -> None:
        """Check for pages with similar or redundant content.

        This is a placeholder implementation that checks for
        similar page names which might indicate duplicates.
        """
        pages = self.page_manager.list_pages()
        page_names = [p.name for p in pages]

        # Check for very similar names (potential duplicates)
        for i, name1 in enumerate(page_names):
            for name2 in page_names[i + 1:]:
                # Simple similarity: same prefix after type marker
                parts1 = name1.split("--", 1)
                parts2 = name2.split("--", 1)

                if len(parts1) > 1 and len(parts2) > 1:
                    # Compare the actual name part (without type prefix)
                    slug1 = parts1[1] if len(parts1) > 1 else parts1[0]
                    slug2 = parts2[1] if len(parts2) > 1 else parts2[0]

                    # Check for high similarity (one is substring of other)
                    if slug1 != slug2 and (slug1 in slug2 or slug2 in slug1):
                        result.add_issue(LintIssue(
                            type=LintIssueType.REDUNDANT_PAGE,
                            severity=LintSeverity.INFO,
                            message=f"Potentially redundant pages: {name1} and {name2}",
                            location=name1,
                            suggestion="Consider merging or clarifying the distinction between these pages",
                        ))