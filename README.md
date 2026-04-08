# Person-Knowledge

LLM-driven personal knowledge management system.

## Quick Start

```bash
# Install
uv sync

# Initialize a wiki
wiki init --path ./mywiki

# Check status
wiki status --path ./mywiki
```

## Structure

- `raw/` - Source documents (articles, papers, notes, docs)
- `wiki/` - Wiki pages (entities, topics, comparisons)
- `.wiki/` - System configuration and metadata

## CLI Commands

```bash
wiki init --path <path>        # Initialize wiki
wiki status --path <path>      # Show wiki status
wiki sources list              # List all sources
wiki fetch <url>               # Fetch web article
wiki parse-pdf <file>          # Parse PDF paper
```

## License

MIT