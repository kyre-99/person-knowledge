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
        self._init_schema_md()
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

    def _init_schema_md(self) -> None:
        """Initialize schema.md with Claude instructions."""
        path = self.wiki_system_path / "schema.md"
        if not path.exists():
            content = """# Wiki Schema for Claude Code

This document describes how Claude Code should maintain this wiki.

## Page Types

### Entity Pages (`wiki/entities/`)

File naming: `{entity_type}--{slug}.md` (e.g., `person--john-doe.md`)

Entity types:
- `person` - People mentioned in sources
- `concept` - Ideas, theories, methods
- `org` - Organizations, companies, institutions
- `place` - Geographic locations

Required frontmatter:
```yaml
type: entity
entity_type: person | concept | org | place
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: [src_001, ...]
```

### Topic Pages (`wiki/topics/`)

File naming: `topic--{slug}.md`

Required frontmatter:
```yaml
type: topic
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: [src_001, ...]
```

### Comparison Pages (`wiki/comparisons/`)

File naming: `comparison--{slug}.md`

Required frontmatter:
```yaml
type: comparison
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: [src_001, ...]
```

## Workflow

### Adding a Source

1. User provides URL, PDF, note, or docs
2. Save to `raw/{type}/` with YAML frontmatter
3. Register in `raw/sources.json`
4. Extract entities and topics
5. Create/update wiki pages
6. Update `wiki/index.md`
7. Append to `wiki/log.md`

### Updating a Page

1. Merge new sources (avoid duplicates)
2. Update `updated` date
3. Add new content to Key Points
4. Update related links
5. Update `wiki/index.md`

## Obsidian Links

- Use `[[page-name]]` for wiki links
- Use `[[../raw/path]]` for source links
- The Graph View visualizes all connections

## Lint Rules

Run `wiki lint` to check for:
- Orphan pages (no incoming links)
- Missing pages (referenced but don't exist)
- Broken links
- Empty pages
- Invalid frontmatter

Use `wiki lint --extended` for additional checks:
- Stale information (not updated in 90+ days)
- Missing classification (entity without entity_type)
- Content conflicts (same source in many pages)
- Redundant pages (similar names)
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

## CLI Commands

```bash
wiki init --path ./mywiki        # Initialize a new wiki
wiki status --path ./mywiki      # Show wiki statistics
wiki sources list               # List all sources
wiki pages list                 # List all wiki pages
wiki fetch <url>                # Fetch web article
wiki parse-pdf <file>           # Parse PDF paper
wiki add-note --title "..."     # Add personal note
wiki search <query>             # Search wiki pages
wiki lint                       # Check wiki health
wiki lint --extended            # Extended health checks
wiki cache status               # Show cache statistics
wiki serve                      # Start MCP server
```

## MCP Tools

When the MCP server is running, use these tools:

### Reading
- `wiki_read_source` - Read a source file by ID
- `wiki_read_page` - Read a wiki page by name
- `wiki_list_sources` - List all sources (optionally filtered by type)
- `wiki_list_pages` - List all pages (optionally filtered by type)
- `wiki_status` - Get wiki statistics and cache info

### Writing
- `wiki_write_page` - Create or update a wiki page
- `wiki_update_page` - Update an existing page
- `wiki_update_index` - Regenerate the index
- `wiki_append_log` - Add a log entry

### Fetching
- `wiki_fetch_url` - Fetch a web URL and add as source
- `wiki_parse_pdf` - Parse a PDF file and add as source

### Graph
- `wiki_graph_build` - Build/rebuild the knowledge graph
- `wiki_graph_neighbors` - Get neighbors of a node
- `wiki_graph_path` - Find path between nodes
- `wiki_graph_hubs` - Get most connected nodes
- `wiki_graph_orphans` - Get isolated nodes

### Search
- `wiki_search` - Search wiki pages (keyword or semantic)

### Health
- `wiki_lint` - Run health checks (optionally extended)

## Workflow

1. **Ingest**: Add source → extract entities/topics → create/update pages
2. **Query**: Read wiki pages → synthesize answer from accumulated knowledge
3. **Maintain**: Run lint checks → fix issues → update connections

## Page Naming

- Entities: `{type}--{slug}.md` (e.g., `person--john-doe.md`)
- Topics: `topic--{slug}.md`
- Comparisons: `comparison--{slug}.md`

See `.wiki/schema.md` for detailed page schemas.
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