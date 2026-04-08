"""CLI commands for person-knowledge wiki management."""

import click
from pathlib import Path
from typing import Optional

from .core import WikiStorage, WikiConfig, SourceManager
from .wiki import PageManager, IndexManager, LogManager


@click.group()
@click.version_option(version="0.1.0")
def main() -> None:
    """Person-Knowledge: LLM-driven personal knowledge management system."""
    pass


@main.command()
@click.option("--path", "-p", default="./wiki", help="Path to create wiki directory")
def init(path: str) -> None:
    """Initialize a new wiki directory with proper structure."""
    wiki_path = Path(path).resolve()

    if wiki_path.exists():
        storage = WikiStorage(wiki_path)
        if storage.is_initialized():
            click.echo(f"Wiki already initialized at {wiki_path}")
            return
        else:
            click.echo(f"Directory exists at {wiki_path}, initializing wiki structure...")

    storage = WikiStorage(wiki_path)
    storage.initialize()

    # Initialize config
    config = WikiConfig(wiki_path)
    config.load()
    config.save()

    click.echo(f"Wiki initialized at {wiki_path}")
    click.echo("\nStructure created:")
    click.echo("  raw/          - Source documents (articles, papers, notes, docs)")
    click.echo("  wiki/         - Wiki pages (entities, topics, comparisons)")
    click.echo("  .wiki/        - System config and metadata")
    click.echo("\nNext steps:")
    click.echo("  wiki sources list --path {path}    # List sources")
    click.echo("  wiki fetch <url> --path {path}     # Add web article")
    click.echo(f"  Open {wiki_path} in Obsidian to browse your wiki")


@main.command("status")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def status_cmd(path: str) -> None:
    """Show wiki status and statistics."""
    wiki_path = Path(path).resolve()

    storage = WikiStorage(wiki_path)
    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    manifest = storage.get_manifest()
    source_count = storage.count_sources()
    page_counts = storage.count_pages()

    total_pages = sum(page_counts.values())

    click.echo(f"Wiki: {wiki_path}")
    click.echo(f"\nStatistics:")
    click.echo(f"  Sources:     {source_count}")
    click.echo(f"  Pages:       {total_pages}")
    click.echo(f"    Entities:  {page_counts['entities']}")
    click.echo(f"    Topics:    {page_counts['topics']}")
    click.echo(f"    Comparisons: {page_counts['comparisons']}")
    click.echo(f"\nLast updated: {manifest.get('last_updated', 'N/A')}")

    if source_count == 0:
        click.echo("\nNo sources yet. Add sources with:")
        click.echo("  wiki fetch <url> --path {path}")
        click.echo("  wiki parse-pdf <file> --path {path}")


# Placeholder for future commands
@main.group("sources")
def sources_group() -> None:
    """Manage source documents."""
    pass


@sources_group.command("list")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--type", "-t", type=click.Choice(["article", "paper", "note", "docs"]), help="Filter by type")
def sources_list(path: str, type: Optional[str]) -> None:
    """List all sources."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = SourceManager(wiki_path)
    sources = manager.registry.list(source_type=type)

    if not sources:
        click.echo("No sources found.")
        if type:
            click.echo(f"Filter: {type}")
        return

    click.echo(f"Sources ({len(sources)}):")
    for source in sources:
        click.echo(f"  [{source.source_type}] {source.id}: {source.title}")


@sources_group.command("show")
@click.argument("source_id")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def source_show(source_id: str, path: str) -> None:
    """Show details of a specific source."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = SourceManager(wiki_path)
    source = manager.registry.get(source_id)

    if not source:
        click.echo(f"Source not found: {source_id}")
        return

    # Display source info
    click.echo(f"Source: {source_id}")
    click.echo(f"  Type: {source.source_type}")
    click.echo(f"  Title: {source.title}")
    click.echo(f"  Path: {source.path}")
    click.echo(f"  URL: {source.source_url or 'N/A'}")
    click.echo(f"  Captured: {source.captured_at}")
    click.echo(f"  SHA256: {source.sha256}")
    if source.tags:
        click.echo(f"  Tags: {', '.join(source.tags)}")

    # Read source file content
    content = manager.read_source(source_id)
    if content:
        click.echo(f"\n--- Content preview ---")
        preview = content[:500] if len(content) > 500 else content
        click.echo(preview)
        if len(content) > 500:
            click.echo(f"\n... ({len(content)} total characters)")


@main.command("add-note")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--title", "-t", required=True, help="Note title")
@click.option("--content", "-c", default="", help="Note content")
@click.option("--tags", help="Comma-separated tags")
def add_note(path: str, title: str, content: str, tags: Optional[str]) -> None:
    """Add a personal note to the wiki."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    manager = SourceManager(wiki_path)
    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    # If no content provided, create minimal content
    if not content:
        content = f"# {title}\n\n"

    source = manager.create_source_file(
        source_type="note",
        title=title,
        content=content,
        tags=tag_list,
    )

    click.echo(f"Note added: {source.id}")
    click.echo(f"  Title: {source.title}")
    click.echo(f"  Path: {source.path}")


@main.command("add-docs")
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--url", "-u", help="Original URL if available")
def add_docs(file_path: str, path: str, url: Optional[str]) -> None:
    """Add a technical documentation file to the wiki."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    manager = SourceManager(wiki_path)
    source_file = Path(file_path).resolve()

    source = manager.add_existing_file(
        file_path=source_file,
        source_type="docs",
        source_url=url,
    )

    click.echo(f"Documentation added: {source.id}")
    click.echo(f"  Title: {source.title}")
    click.echo(f"  Path: {source.path}")


@main.command("fetch")
@click.argument("url")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--title", "-t", help="Override title (auto-detected by default)")
def fetch_url_cmd(url: str, path: str, title: Optional[str]) -> None:
    """Fetch a web page and add it as a source."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    # Import fetcher
    try:
        from .fetch.web import WebFetcher
    except ImportError:
        click.echo("Error: scrapling not installed")
        click.echo("Install with: uv sync --extra fetch")
        return

    click.echo(f"Fetching: {url}")

    # Fetch content
    fetcher = WebFetcher(download_images=True)
    fetched_title, markdown, images = fetcher.fetch(url)

    # Use override title if provided
    final_title = title or fetched_title

    click.echo(f"Title: {final_title}")
    click.echo(f"Images found: {len(images)}")

    # Download images
    if images:
        images_dir = wiki_path / "raw" / "images"
        url_to_local = fetcher.download_images(images, images_dir)
        click.echo(f"Images downloaded: {len(url_to_local)}")

        # Replace URLs in markdown
        markdown = fetcher.replace_image_urls(markdown, url_to_local)

    # Add to wiki
    manager = SourceManager(wiki_path)
    source = manager.create_source_file(
        source_type="article",
        title=final_title,
        content=markdown,
        source_url=url,
    )

    click.echo(f"Article added: {source.id}")
    click.echo(f"  Path: {source.path}")


@main.command("parse-pdf")
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--title", "-t", help="Override title (auto-detected by default)")
def parse_pdf_cmd(file_path: str, path: str, title: Optional[str]) -> None:
    """Parse a PDF file and add it as a source."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    # Import parser
    try:
        from .fetch.pdf import PDFParser
    except ImportError:
        click.echo("Error: PyMuPDF not installed")
        click.echo("Install with: uv add pymupdf")
        return

    pdf_file = Path(file_path).resolve()
    click.echo(f"Parsing: {pdf_file.name}")

    # Parse PDF
    parser = PDFParser(extract_images=True)
    parsed_title, markdown, images = parser.parse(pdf_file)

    # Use override title if provided
    final_title = title or parsed_title

    click.echo(f"Title: {final_title}")
    click.echo(f"Images extracted: {len(images)}")

    # Save images
    if images:
        images_dir = wiki_path / "raw" / "images"
        saved_paths = parser.save_images(images, images_dir)
        click.echo(f"Images saved: {len(saved_paths)}")

    # Add to wiki
    manager = SourceManager(wiki_path)
    source = manager.create_source_file(
        source_type="paper",
        title=final_title,
        content=markdown,
    )

    click.echo(f"Paper added: {source.id}")
    click.echo(f"  Path: {source.path}")


# Placeholder groups for future commands
@main.group("pages")
def pages_group() -> None:
    """Manage wiki pages."""
    pass


@pages_group.command("list")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--type", "-t", type=click.Choice(["entity", "topic", "comparison"]), help="Filter by type")
def pages_list(path: str, type: Optional[str]) -> None:
    """List all wiki pages."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    pages = []

    # Scan wiki directories
    categories = ["entities", "topics", "comparisons"]
    type_map = {"entities": "entity", "topics": "topic", "comparisons": "comparison"}

    for category in categories:
        if type and type_map[category] != type:
            continue
        category_path = storage.wiki_content_path / category
        if category_path.exists():
            for md_file in category_path.glob("*.md"):
                if md_file.name in ("index.md", "log.md"):
                    continue
                pages.append({
                    "name": md_file.stem,
                    "type": type_map[category],
                    "path": str(md_file.relative_to(wiki_path)),
                })

    if not pages:
        click.echo("No pages found.")
        return

    click.echo(f"Pages ({len(pages)}):")
    for page in sorted(pages, key=lambda p: p["name"]):
        click.echo(f"  [{page['type']}] {page['name']}")


@pages_group.command("show")
@click.argument("name")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def page_show(name: str, path: str) -> None:
    """Show content of a wiki page."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    # Find page by name
    categories = ["entities", "topics", "comparisons"]
    found_path = None

    for category in categories:
        possible_path = storage.wiki_content_path / category / f"{name}.md"
        if possible_path.exists():
            found_path = possible_path
            break

    if not found_path:
        click.echo(f"Page not found: {name}")
        return

    click.echo(found_path.read_text())


@pages_group.command("create")
@click.argument("page_type", type=click.Choice(["entity", "topic", "comparison"]))
@click.option("--name", "-n", required=True, help="Page title/name")
@click.option("--entity-type", "-e", type=click.Choice(["person", "concept", "org", "place"]), help="Entity type (for entity pages)")
@click.option("--sources", "-s", help="Comma-separated source IDs")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def page_create(page_type: str, name: str, entity_type: Optional[str], sources: Optional[str], path: str) -> None:
    """Create a new wiki page."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    if page_type == "entity" and not entity_type:
        click.echo("Error: --entity-type is required for entity pages")
        click.echo("Choices: person, concept, org, place")
        return

    manager = PageManager(wiki_path)
    source_list = [s.strip() for s in sources.split(",")] if sources else []

    try:
        page = manager.create_page(
            page_type=page_type,
            title=name,
            entity_type=entity_type,
            sources=source_list,
        )

        click.echo(f"Page created: {page.name}")
        click.echo(f"  Type: {page.page_type}")
        if page.entity_type:
            click.echo(f"  Entity type: {page.entity_type}")
        click.echo(f"  Path: {page.path}")
        click.echo(f"  Sources: {len(page.sources)}")

    except ValueError as e:
        click.echo(f"Error: {e}")


@pages_group.command("update")
@click.argument("name")
@click.option("--sources", "-s", help="Comma-separated source IDs to add")
@click.option("--related", "-r", help="Comma-separated related page names")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def page_update_cmd(name: str, sources: Optional[str], related: Optional[str], path: str) -> None:
    """Update an existing wiki page."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = PageManager(wiki_path)
    source_list = [s.strip() for s in sources.split(",")] if sources else None
    related_list = [r.strip() for r in related.split(",")] if related else None

    try:
        page = manager.update_page(
            name=name,
            sources=source_list,
            related=related_list,
        )

        click.echo(f"Page updated: {page.name}")
        click.echo(f"  Updated: {page.updated}")
        click.echo(f"  Sources: {len(page.sources)}")
        if page.related:
            click.echo(f"  Related: {len(page.related)}")

    except ValueError as e:
        click.echo(f"Error: {e}")


# Index management commands
@main.command("index-update")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def index_update_cmd(path: str) -> None:
    """Update the wiki index.md file."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = IndexManager(wiki_path)
    manager.update()

    click.echo("Index updated.")
    stats = manager.get_stats()
    click.echo(f"  Pages: {stats['pages']}")
    click.echo(f"  Sources: {stats['sources']}")


@main.command("index-stats")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def index_stats_cmd(path: str) -> None:
    """Show wiki statistics."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = IndexManager(wiki_path)
    stats = manager.get_stats()

    click.echo("Wiki Statistics:")
    click.echo(f"  Total pages: {stats['pages']}")
    click.echo(f"  Total sources: {stats['sources']}")
    click.echo(f"  Entities: {stats['entities']}")
    click.echo(f"    People: {stats['people']}")
    click.echo(f"    Concepts: {stats['concepts']}")
    click.echo(f"    Organizations: {stats['organizations']}")
    click.echo(f"    Places: {stats['places']}")
    click.echo(f"  Topics: {stats['topics']}")
    click.echo(f"  Comparisons: {stats['comparisons']}")


# Log management commands
@main.command("log-view")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--limit", "-l", default=10, help="Number of recent entries to show")
def log_view_cmd(path: str, limit: int) -> None:
    """View recent log entries."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    manager = LogManager(wiki_path)
    entries = manager.get_recent_entries(limit)

    if not entries:
        click.echo("No log entries yet.")
        return

    click.echo(f"Recent log entries ({len(entries)}):")
    for entry in entries:
        click.echo(f"  {entry}")


@main.command("serve")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def serve_cmd(path: str) -> None:
    """Start the MCP server for Claude Code integration."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        click.echo("Run 'wiki init --path {path}' first")
        return

    # Import and run MCP server
    try:
        from .mcp_server import create_mcp_server
        click.echo(f"Starting MCP server for wiki at {wiki_path}")
        click.echo("Press Ctrl+C to stop")
        server = create_mcp_server(wiki_path)
        server.run()
    except ImportError:
        click.echo("Error: MCP not installed")
        click.echo("Install with: uv sync --extra mcp")


@main.command("search")
@click.argument("query")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--type", "-t", type=click.Choice(["entity", "topic", "comparison"]), help="Filter by page type")
@click.option("--limit", "-l", default=10, help="Maximum results (default: 10)")
@click.option("--semantic", "-s", is_flag=True, help="Use semantic search (requires sentence-transformers)")
def search_cmd(query: str, path: str, type: Optional[str], limit: int, semantic: bool) -> None:
    """Search wiki pages.

    By default, uses BM25 keyword search. Use --semantic for semantic search.
    """
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    try:
        if semantic:
            from .wiki.search import SemanticSearchEngine
            engine = SemanticSearchEngine(wiki_path)
            if not engine.is_available():
                click.echo("Error: Semantic search not available")
                click.echo("Install with: uv sync --extra search")
                return
        else:
            from .wiki.search import SearchEngine
            engine = SearchEngine(wiki_path)
    except ImportError as e:
        click.echo(f"Error: {e}")
        if semantic:
            click.echo("Install with: uv sync --extra search")
        else:
            click.echo("Install with: uv sync --extra search")
        return

    results = engine.search(query, page_type=type, limit=limit)

    if not results:
        click.echo(f"No results found for: {query}")
        return

    click.echo(f"Search results for '{query}' ({len(results)} found):")
    click.echo()

    for result in results:
        click.echo(f"  [{result.page_type}] {result.page_name}")
        click.echo(f"    Score: {result.score}")
        click.echo(f"    Title: {result.title}")
        if result.snippet:
            click.echo(f"    Snippet: {result.snippet[:100]}...")
        click.echo()


@main.command("lint")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--extended", "-e", is_flag=True, help="Run extended checks (stale info, conflicts, etc.)")
@click.option("--stale-days", default=90, help="Days threshold for stale info check (default: 90)")
def lint_cmd(path: str, extended: bool, stale_days: int) -> None:
    """Run health checks on the wiki."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    from .lint import WikiLinter
    linter = WikiLinter(wiki_path)
    result = linter.lint(extended=extended, stale_days=stale_days)

    # Display results
    if result.is_healthy:
        click.echo("✓ Wiki is healthy!")
    else:
        click.echo("✗ Issues found:")

    check_type = "Extended" if extended else "Core"
    click.echo(f"\n{check_type} check: {result.pages_checked} pages, {result.sources_checked} sources")
    click.echo(f"Found {len(result.issues)} issues ({len(result.errors)} errors, {len(result.warnings)} warnings)")

    if result.issues:
        click.echo("\nIssues:")
        for issue in result.issues:
            severity = issue.severity.value.upper()
            click.echo(f"  [{severity}] {issue.type.value}: {issue.message}")
            if issue.location:
                click.echo(f"    Location: {issue.location}")
            if issue.suggestion:
                click.echo(f"    Suggestion: {issue.suggestion}")


# Cache management commands
@main.group("cache")
def cache_group() -> None:
    """Manage SHA256 cache for source processing."""
    pass


@cache_group.command("status")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
def cache_status_cmd(path: str) -> None:
    """Show cache statistics and status."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    from .core import CacheManager
    cache_manager = CacheManager(wiki_path)
    stats = cache_manager.get_stats()

    click.echo(f"Cache Status: {wiki_path}")
    click.echo(f"\nStatistics:")
    click.echo(f"  Cached sources: {stats['total_entries']}")
    click.echo(f"  Entities extracted: {stats['total_entities_extracted']}")
    click.echo(f"  Topics extracted: {stats['total_topics_extracted']}")
    click.echo(f"  Pages created: {stats['total_pages_created']}")

    cache_dir = wiki_path / ".wiki" / "cache"
    if cache_dir.exists():
        click.echo(f"\nCache directory: {cache_dir}")
    else:
        click.echo("\nCache directory not yet created")


@cache_group.command("list")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.option("--limit", "-l", default=10, help="Maximum entries to show")
def cache_list_cmd(path: str, limit: int) -> None:
    """List cached source entries."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    from .core import CacheManager
    cache_manager = CacheManager(wiki_path)
    entries = cache_manager.list_all()

    if not entries:
        click.echo("No cache entries found.")
        return

    click.echo(f"Cached sources ({len(entries)}):")
    for entry in entries[:limit]:
        click.echo(f"  [{entry.extracted_at}] {entry.source_path}")
        click.echo(f"    Hash: {entry.source_hash[:16]}...")
        click.echo(f"    Entities: {len(entry.entities)}, Topics: {len(entry.topics)}")

    if len(entries) > limit:
        click.echo(f"  ... and {len(entries) - limit} more entries")


@cache_group.command("clear")
@click.option("--path", "-p", default="./wiki", help="Path to wiki directory")
@click.confirmation_option(prompt="Are you sure you want to clear all cache entries?")
def cache_clear_cmd(path: str) -> None:
    """Clear all cache entries."""
    wiki_path = Path(path).resolve()
    storage = WikiStorage(wiki_path)

    if not storage.is_initialized():
        click.echo(f"Wiki not initialized at {wiki_path}")
        return

    from .core import CacheManager
    cache_manager = CacheManager(wiki_path)
    count = cache_manager.clear()

    click.echo(f"Cleared {count} cache entries")


if __name__ == "__main__":
    main()