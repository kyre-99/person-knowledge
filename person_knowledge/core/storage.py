"""Wiki file storage management."""

import json
from pathlib import Path
from typing import Any


class WikiStorage:
    """Manages wiki directory structure and file operations."""

    # Required directories
    RAW_SUBDIRS = ["articles", "papers", "notes", "docs", "images"]
    WIKI_SUBDIRS = ["entities", "topics", "comparisons"]
    WIKI_SYSTEM_DIR = ".wiki"
    WIKI_SYSTEM_SUBDIRS = ["cache"]

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.raw_path = wiki_path / "raw"
        self.wiki_content_path = wiki_path / "wiki"
        self.wiki_system_path = wiki_path / ".wiki"

    def initialize(self) -> None:
        """Initialize complete wiki directory structure."""
        # Create raw directories
        for subdir in self.RAW_SUBDIRS:
            (self.raw_path / subdir).mkdir(parents=True, exist_ok=True)

        # Create wiki content directories
        for subdir in self.WIKI_SUBDIRS:
            (self.wiki_content_path / subdir).mkdir(parents=True, exist_ok=True)

        # Create system directories
        for subdir in self.WIKI_SYSTEM_SUBDIRS:
            (self.wiki_system_path / subdir).mkdir(parents=True, exist_ok=True)

        # Initialize empty JSON files
        self._init_json_file(self.raw_path / "sources.json", {"sources": []})
        self._init_json_file(self.wiki_system_path / "graph.json", {"nodes": [], "edges": []})
        self._init_json_file(self.wiki_system_path / "manifest.json", self._get_initial_manifest())

        # Initialize markdown files
        self._init_index_md()
        self._init_log_md()
        self._init_claude_md()

    def _init_json_file(self, path: Path, content: dict[str, Any]) -> None:
        """Initialize JSON file if not exists."""
        if not path.exists():
            path.write_text(json.dumps(content, indent=2))

    def _get_initial_manifest(self) -> dict[str, Any]:
        """Get initial manifest content."""
        return {
            "pages": 0,
            "sources": 0,
            "entities": 0,
            "topics": 0,
            "comparisons": 0,
            "last_updated": None,
        }

    def _init_index_md(self) -> None:
        """Initialize index.md with template."""
        path = self.wiki_content_path / "index.md"
        if not path.exists():
            content = """# Wiki Index

> Last updated: N/A · 0 pages · 0 sources

## Entities

### People

*No people entities yet.*

### Concepts

*No concept entities yet.*

### Organizations

*No organization entities yet.*

### Places

*No place entities yet.*

## Topics

*No topics yet.*

## Comparisons

*No comparisons yet.*

## Sources

*No sources yet.*

---
*Auto-generated. Updated on every ingest.*
"""
            path.write_text(content)

    def _init_log_md(self) -> None:
        """Initialize log.md with template."""
        path = self.wiki_content_path / "log.md"
        if not path.exists():
            content = """# Wiki Log

---
*Append-only. Do not edit entries.*
"""
            path.write_text(content)

    def _init_claude_md(self) -> None:
        """Initialize CLAUDE.md for Claude Code integration."""
        path = self.wiki_path / "CLAUDE.md"
        if not path.exists():
            content = """# Personal Knowledge Wiki

This wiki is maintained by Claude Code via MCP tools.

## Structure

- `raw/` - Immutable source documents (articles, papers, notes, docs)
- `wiki/` - LLM-generated pages (entities, topics, comparisons)
- `.wiki/` - System configuration and metadata

## Commands

Use CLI commands to manage the wiki:

```bash
wiki init --path ./mywiki        # Initialize a new wiki
wiki status --path ./mywiki      # Show wiki statistics
wiki sources list               # List all sources
wiki fetch <url>                # Fetch web article
wiki parse-pdf <file>           # Parse PDF paper
```

## MCP Tools (Phase 2)

Once MCP server is running, Claude Code can use these tools:

- `wiki_read_source` - Read a source file
- `wiki_read_page` - Read a wiki page
- `wiki_write_page` - Create/update wiki page
- `wiki_list_sources` - List all sources
- `wiki_list_pages` - List all pages
- `wiki_fetch_url` - Fetch URL and save
- `wiki_status` - Get wiki status

## Workflow

1. **Ingest**: Add source → entities/topics extracted → pages created
2. **Query**: Claude reads wiki pages → synthesizes answer
3. **Maintain**: Lint checks health → suggests fixes
"""
            path.write_text(content)

    def is_initialized(self) -> bool:
        """Check if wiki directory is properly initialized."""
        required_paths = [
            self.raw_path,
            self.wiki_content_path,
            self.wiki_system_path,
            self.raw_path / "sources.json",
            self.wiki_system_path / "manifest.json",
            self.wiki_content_path / "index.md",
            self.wiki_content_path / "log.md",
        ]
        return all(p.exists() for p in required_paths)

    def get_manifest(self) -> dict[str, Any]:
        """Read manifest.json."""
        path = self.wiki_system_path / "manifest.json"
        if path.exists():
            return json.loads(path.read_text())
        return self._get_initial_manifest()

    def update_manifest(self, **updates: Any) -> None:
        """Update manifest.json with new values."""
        manifest = self.get_manifest()
        manifest.update(updates)
        if "last_updated" not in updates:
            from datetime import datetime
            manifest["last_updated"] = datetime.now().strftime("%Y-%m-%d")
        (self.wiki_system_path / "manifest.json").write_text(
            json.dumps(manifest, indent=2)
        )

    def count_sources(self) -> int:
        """Count number of sources in sources.json."""
        path = self.raw_path / "sources.json"
        if path.exists():
            data = json.loads(path.read_text())
            return len(data.get("sources", []))
        return 0

    def count_pages(self) -> dict[str, int]:
        """Count pages in each wiki category."""
        counts = {
            "entities": 0,
            "topics": 0,
            "comparisons": 0,
        }
        for category in self.WIKI_SUBDIRS:
            category_path = self.wiki_content_path / category
            if category_path.exists():
                # Count .md files excluding index.md and log.md
                counts[category] = len(
                    [f for f in category_path.glob("*.md") if f.name not in ("index.md", "log.md")]
                )
        return counts