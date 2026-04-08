# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

```bash
# Install dependencies
uv sync

# Install with all optional extras
uv sync --all-extras

# Install specific extras
uv sync --extra fetch --extra pdf --extra mcp --extra graph --extra search

# Run tests (all 266 tests)
uv run pytest tests/

# Run specific test file
uv run pytest tests/test_cli.py

# Run single test
uv run pytest tests/test_cli.py::TestCLIInit::test_init_creates_wiki_structure -v

# Run tests with coverage
uv run pytest tests/ --cov=person_knowledge --cov-report=term-missing

# Run CLI
uv run wiki --help

# Run MCP server
uv run wiki serve --path ./mywiki
```

## Architecture

This is an LLM-driven personal knowledge management system that stores wiki pages as markdown files for use with Obsidian.

### Three-Layer Storage

```
wiki_root/
├── raw/                    # Immutable source documents
│   ├── articles/           # Web articles (markdown)
│   ├── papers/             # PDF papers (markdown)
│   ├── notes/              # Personal notes
│   ├── docs/               # Technical docs
│   ├── images/             # Downloaded images
│   └── sources.json        # Source registry
├── wiki/                   # LLM-generated pages
│   ├── entities/           # Person, concept, org, place pages
│   ├── topics/             # Topic aggregation pages
│   ├── comparisons/        # Comparison pages
│   ├── index.md            # Wiki catalog
│   └── log.md              # Activity log
└── .wiki/                  # System layer
    ├── config.json         # User config
    ├── schema.md           # Page schemas for Claude
    ├── cache/              # SHA256 cache files
    ├── graph.json          # NetworkX knowledge graph
    └── pages.json          # Page registry
```

### Module Responsibilities

| Module | Purpose |
|--------|---------|
| `core/storage.py` | Directory structure, file initialization |
| `core/sources.py` | Source registry, YAML frontmatter handling |
| `core/cache.py` | SHA256-based cache to avoid reprocessing |
| `wiki/page.py` | Page creation/update with Jinja2 templates |
| `wiki/templates.py` | Template rendering for page types |
| `wiki/search.py` | BM25 keyword + optional semantic search |
| `wiki/graph.py` | NetworkX knowledge graph operations |
| `lint/validator.py` | Health checks (orphans, broken links, etc.) |
| `mcp_server.py` | MCP tools for Claude Code integration |

### Page Naming Convention

- Entities: `{entity_type}--{slug}.md` (e.g., `person--john-doe.md`)
- Topics: `topic--{slug}.md`
- Comparisons: `comparison--{slug}.md`

Entity types: `person`, `concept`, `org`, `place`

### Key Patterns

1. **Registry Pattern**: `PageRegistry` and `SourceRegistry` maintain JSON registries alongside markdown files
2. **Lazy Loading**: Managers use `@property` for lazy-loading dependencies (e.g., `PageManager.index_manager`)
3. **Optional Dependencies**: Import guards with fallback behavior (`HAS_JINJA2`, `HAS_NETWORKX`)
4. **Template Fallback**: `PageManager` uses Jinja2 templates if available, falls back to hardcoded generation

## Optional Dependencies

| Extra | Package | Purpose |
|-------|---------|---------|
| `fetch` | scrapling | Web page fetching |
| `pdf` | pymupdf | PDF parsing |
| `mcp` | mcp | MCP server for Claude Code |
| `graph` | networkx | Knowledge graph operations |
| `search` | rank-bm25, sentence-transformers | BM25 + semantic search |

## MCP Tools

When the MCP server is running (`wiki serve`), these tools are available:

- `wiki_read_source`, `wiki_read_page`, `wiki_write_page`, `wiki_update_page`
- `wiki_list_sources`, `wiki_list_pages`, `wiki_status`
- `wiki_fetch_url`, `wiki_parse_pdf`
- `wiki_search` (keyword/semantic)
- `wiki_graph_build`, `wiki_graph_neighbors`, `wiki_graph_path`, `wiki_graph_hubs`, `wiki_graph_orphans`
- `wiki_lint` (with optional `extended: true`)