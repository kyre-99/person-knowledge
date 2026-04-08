"""Wiki log management: log.md entries and updates."""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class LogManager:
    """Manages wiki log.md file for tracking operations."""

    # Log entry types
    ENTRY_TYPES = ["ingest", "create", "update", "delete", "query"]

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.wiki_content_path = wiki_path / "wiki"
        self.log_path = self.wiki_content_path / "log.md"

    def append(
        self,
        entry_type: str,
        title: str,
        details: Optional[list[str]] = None,
    ) -> None:
        """Append a new log entry."""
        if entry_type not in self.ENTRY_TYPES:
            raise ValueError(f"Invalid entry type: {entry_type}")

        # Ensure directory exists
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        # Format entry
        entry = self._format_entry(entry_type, title, details)

        # Append to file
        current = self.read()
        new_content = current.rstrip() + "\n\n" + entry
        self.log_path.write_text(new_content)

    def _format_entry(
        self,
        entry_type: str,
        title: str,
        details: Optional[list[str]] = None,
    ) -> str:
        """Format a log entry."""
        now = datetime.now().strftime("%Y-%m-%d")
        parts = []

        # Header with timestamp
        parts.append(f"## [{now}] {entry_type} | {title}\n")

        # Details
        if details:
            for detail in details:
                parts.append(f"- {detail}\n")

        return "".join(parts)

    def read(self) -> str:
        """Read current log.md content."""
        if self.log_path.exists():
            return self.log_path.read_text()
        return self._get_initial_log()

    def _get_initial_log(self) -> str:
        """Get initial log.md template."""
        return """# Wiki Log

---
*Append-only. Do not edit entries.*
"""

    def log_ingest(
        self,
        source_type: str,
        source_title: str,
        source_link: str,
        pages_created: Optional[list[str]] = None,
    ) -> None:
        """Log an ingest operation."""
        title = f"{source_type.capitalize()}: {source_title}"
        details = [f"Source: {source_link}"]

        if pages_created:
            for page_name in pages_created:
                details.append(f"Created: [[{page_name}]]")

        details.append("Updated: [[index]]")

        self.append("ingest", title, details)

    def log_create(
        self,
        page_type: str,
        page_name: str,
        sources: Optional[list[str]] = None,
    ) -> None:
        """Log a page creation."""
        title = f"{page_type.capitalize()}: {page_name}"
        details = [f"Page: [[{page_name}]]"]

        if sources:
            for source_id in sources:
                details.append(f"Source: [[{source_id}]]")

        details.append("Updated: [[index]]")

        self.append("create", title, details)

    def log_update(
        self,
        page_name: str,
        sources_added: Optional[list[str]] = None,
        related_added: Optional[list[str]] = None,
    ) -> None:
        """Log a page update."""
        title = f"Update: {page_name}"
        details = [f"Page: [[{page_name}]]"]

        if sources_added:
            for source_id in sources_added:
                details.append(f"Source added: [[{source_id}]]")

        if related_added:
            for related_name in related_added:
                details.append(f"Related added: [[{related_name}]]")

        details.append("Updated: [[index]]")

        self.append("update", title, details)

    def log_delete(
        self,
        page_type: str,
        page_name: str,
    ) -> None:
        """Log a page deletion."""
        title = f"Delete: {page_name}"
        details = [
            f"Page: [[{page_name}]]",
            "Updated: [[index]]",
        ]

        self.append("delete", title, details)

    def log_query(
        self,
        query_type: str,
        query_content: str,
        results: Optional[list[str]] = None,
    ) -> None:
        """Log a query operation."""
        title = f"{query_type}: {query_content[:50]}"

        details = []
        if results:
            for result in results[:5]:  # Limit to 5 results
                details.append(f"Result: [[{result}]]")

        self.append("query", title, details)

    def get_recent_entries(self, limit: int = 10) -> list[str]:
        """Get recent log entries."""
        content = self.read()

        # Parse entries (lines starting with "## [")
        entries = []
        for line in content.split("\n"):
            if line.startswith("## ["):
                entries.append(line)

        return entries[-limit:] if entries else []