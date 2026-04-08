"""MCP Server implementation for Claude Code integration."""

import json
from pathlib import Path
from typing import Any, Optional

from mcp.server import Server
from mcp.types import Tool, TextContent

from .core import WikiStorage, SourceManager
from .wiki import PageManager, IndexManager, LogManager, KnowledgeGraph
from .fetch import WebFetcher, PDFParser
from .lint import WikiLinter


class WikiMCPServer:
    """MCP Server for wiki operations."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.storage = WikiStorage(wiki_path)
        self.source_manager = SourceManager(wiki_path)
        self.page_manager = PageManager(wiki_path)
        self.index_manager = IndexManager(wiki_path)
        self.log_manager = LogManager(wiki_path)
        self.graph = KnowledgeGraph(wiki_path)

        # Create MCP server instance
        self.server = Server("person-knowledge")
        self._register_tools()

    def _register_tools(self) -> None:
        """Register all MCP tools."""
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="wiki_read_source",
                    description="Read a source file from raw/ directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "source_id": {
                                "type": "string",
                                "description": "Source ID (e.g., src_001)"
                            }
                        },
                        "required": ["source_id"]
                    }
                ),
                Tool(
                    name="wiki_read_page",
                    description="Read a wiki page from wiki/ directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "page_name": {
                                "type": "string",
                                "description": "Page name (e.g., person--john-doe)"
                            }
                        },
                        "required": ["page_name"]
                    }
                ),
                Tool(
                    name="wiki_write_page",
                    description="Create or update a wiki page",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "page_type": {
                                "type": "string",
                                "enum": ["entity", "topic", "comparison"],
                                "description": "Type of page"
                            },
                            "title": {
                                "type": "string",
                                "description": "Page title"
                            },
                            "entity_type": {
                                "type": "string",
                                "enum": ["person", "concept", "org", "place"],
                                "description": "Entity type (for entity pages only)"
                            },
                            "sources": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of source IDs"
                            },
                            "content": {
                                "type": "string",
                                "description": "Additional content to append"
                            }
                        },
                        "required": ["page_type", "title"]
                    }
                ),
                Tool(
                    name="wiki_update_page",
                    description="Update an existing wiki page",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "page_name": {
                                "type": "string",
                                "description": "Page name to update"
                            },
                            "sources": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Source IDs to add"
                            },
                            "related": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Related page names to add"
                            }
                        },
                        "required": ["page_name"]
                    }
                ),
                Tool(
                    name="wiki_update_index",
                    description="Update the wiki index.md file",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="wiki_append_log",
                    description="Append a log entry to log.md",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "entry_type": {
                                "type": "string",
                                "enum": ["ingest", "create", "update", "delete", "query"],
                                "description": "Type of log entry"
                            },
                            "title": {
                                "type": "string",
                                "description": "Entry title"
                            },
                            "details": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Additional details"
                            }
                        },
                        "required": ["entry_type", "title"]
                    }
                ),
                Tool(
                    name="wiki_list_sources",
                    description="List all sources in the wiki",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "source_type": {
                                "type": "string",
                                "enum": ["article", "paper", "note", "docs"],
                                "description": "Filter by source type"
                            }
                        }
                    }
                ),
                Tool(
                    name="wiki_list_pages",
                    description="List all wiki pages",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "page_type": {
                                "type": "string",
                                "enum": ["entity", "topic", "comparison"],
                                "description": "Filter by page type"
                            }
                        }
                    }
                ),
                Tool(
                    name="wiki_fetch_url",
                    description="Fetch a web URL and add as source",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "URL to fetch"
                            },
                            "title": {
                                "type": "string",
                                "description": "Override title (optional)"
                            }
                        },
                        "required": ["url"]
                    }
                ),
                Tool(
                    name="wiki_parse_pdf",
                    description="Parse a PDF file and add as source",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to PDF file"
                            },
                            "title": {
                                "type": "string",
                                "description": "Override title (optional)"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                Tool(
                    name="wiki_status",
                    description="Get wiki status and statistics",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="wiki_graph_build",
                    description="Build or rebuild the knowledge graph",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="wiki_graph_neighbors",
                    description="Get neighboring nodes in the graph",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "node_id": {
                                "type": "string",
                                "description": "Node ID (e.g., person--john-doe)"
                            },
                            "depth": {
                                "type": "integer",
                                "description": "Depth to search (default: 1)",
                                "default": 1
                            }
                        },
                        "required": ["node_id"]
                    }
                ),
                Tool(
                    name="wiki_graph_path",
                    description="Find path between two nodes",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "source": {
                                "type": "string",
                                "description": "Source node ID"
                            },
                            "target": {
                                "type": "string",
                                "description": "Target node ID"
                            }
                        },
                        "required": ["source", "target"]
                    }
                ),
                Tool(
                    name="wiki_graph_hubs",
                    description="Get hub nodes (highly connected)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "limit": {
                                "type": "integer",
                                "description": "Number of hubs to return (default: 10)",
                                "default": 10
                            }
                        }
                    }
                ),
                Tool(
                    name="wiki_graph_orphans",
                    description="Get orphan nodes (no connections)",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="wiki_lint",
                    description="Run health checks on the wiki",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "extended": {
                                "type": "boolean",
                                "description": "Run extended checks (stale info, conflicts, etc.)",
                                "default": False
                            },
                            "stale_days": {
                                "type": "integer",
                                "description": "Days threshold for stale info check (default: 90)",
                                "default": 90
                            }
                        }
                    }
                ),
                Tool(
                    name="wiki_search",
                    description="Search wiki pages by keyword or semantic similarity",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query"
                            },
                            "page_type": {
                                "type": "string",
                                "enum": ["entity", "topic", "comparison"],
                                "description": "Filter by page type"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum results (default: 10)",
                                "default": 10
                            },
                            "semantic": {
                                "type": "boolean",
                                "description": "Use semantic search (requires sentence-transformers)",
                                "default": False
                            }
                        },
                        "required": ["query"]
                    }
                ),
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
            try:
                result = await self._handle_tool(name, arguments)
                return [TextContent(type="text", text=result)]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]

    async def _handle_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Handle tool execution."""
        if not self.storage.is_initialized():
            return "Error: Wiki not initialized. Run 'wiki init' first."

        if name == "wiki_read_source":
            return self._read_source(arguments.get("source_id", ""))

        elif name == "wiki_read_page":
            return self._read_page(arguments.get("page_name", ""))

        elif name == "wiki_write_page":
            return self._write_page(
                page_type=arguments.get("page_type", ""),
                title=arguments.get("title", ""),
                entity_type=arguments.get("entity_type"),
                sources=arguments.get("sources", []),
                content=arguments.get("content"),
            )

        elif name == "wiki_update_page":
            return self._update_page(
                page_name=arguments.get("page_name", ""),
                sources=arguments.get("sources"),
                related=arguments.get("related"),
            )

        elif name == "wiki_update_index":
            return self._update_index()

        elif name == "wiki_append_log":
            return self._append_log(
                entry_type=arguments.get("entry_type", ""),
                title=arguments.get("title", ""),
                details=arguments.get("details"),
            )

        elif name == "wiki_list_sources":
            return self._list_sources(arguments.get("source_type"))

        elif name == "wiki_list_pages":
            return self._list_pages(arguments.get("page_type"))

        elif name == "wiki_fetch_url":
            return self._fetch_url(
                url=arguments.get("url", ""),
                title=arguments.get("title"),
            )

        elif name == "wiki_parse_pdf":
            return self._parse_pdf(
                file_path=arguments.get("file_path", ""),
                title=arguments.get("title"),
            )

        elif name == "wiki_status":
            return self._get_status()

        elif name == "wiki_graph_build":
            return self._graph_build()

        elif name == "wiki_graph_neighbors":
            return self._graph_neighbors(
                node_id=arguments.get("node_id", ""),
                depth=arguments.get("depth", 1),
            )

        elif name == "wiki_graph_path":
            return self._graph_path(
                source=arguments.get("source", ""),
                target=arguments.get("target", ""),
            )

        elif name == "wiki_graph_hubs":
            return self._graph_hubs(limit=arguments.get("limit", 10))

        elif name == "wiki_graph_orphans":
            return self._graph_orphans()

        elif name == "wiki_lint":
            return self._lint(
                extended=arguments.get("extended", False),
                stale_days=arguments.get("stale_days", 90),
            )

        elif name == "wiki_search":
            return self._search(
                query=arguments.get("query", ""),
                page_type=arguments.get("page_type"),
                limit=arguments.get("limit", 10),
                semantic=arguments.get("semantic", False),
            )

        else:
            return f"Unknown tool: {name}"

    def _read_source(self, source_id: str) -> str:
        """Read a source file."""
        content = self.source_manager.read_source(source_id)
        if content:
            return content
        return f"Source not found: {source_id}"

    def _read_page(self, page_name: str) -> str:
        """Read a wiki page."""
        content = self.page_manager.read_page(page_name)
        if content:
            return content
        return f"Page not found: {page_name}"

    def _write_page(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str],
        sources: list[str],
        content: Optional[str],
    ) -> str:
        """Create or update a wiki page."""
        try:
            page = self.page_manager.create_page(
                page_type=page_type,
                title=title,
                entity_type=entity_type,
                sources=sources,
                content=content,
            )
            return f"Page created: {page.name}\nPath: {page.path}"
        except ValueError as e:
            return f"Error: {str(e)}"

    def _update_page(
        self,
        page_name: str,
        sources: Optional[list[str]],
        related: Optional[list[str]],
    ) -> str:
        """Update an existing wiki page."""
        try:
            page = self.page_manager.update_page(
                name=page_name,
                sources=sources,
                related=related,
            )
            return f"Page updated: {page.name}"
        except ValueError as e:
            return f"Error: {str(e)}"

    def _update_index(self) -> str:
        """Update the wiki index."""
        self.index_manager.update()
        stats = self.index_manager.get_stats()
        return f"Index updated. Pages: {stats['pages']}, Sources: {stats['sources']}"

    def _append_log(
        self,
        entry_type: str,
        title: str,
        details: Optional[list[str]],
    ) -> str:
        """Append a log entry."""
        self.log_manager.append(entry_type, title, details)
        return f"Log entry added: {entry_type} | {title}"

    def _list_sources(self, source_type: Optional[str]) -> str:
        """List all sources."""
        sources = self.source_manager.registry.list(source_type=source_type)
        if not sources:
            return "No sources found."

        lines = [f"Sources ({len(sources)}):"]
        for source in sources:
            lines.append(f"  [{source.source_type}] {source.id}: {source.title}")
        return "\n".join(lines)

    def _list_pages(self, page_type: Optional[str]) -> str:
        """List all wiki pages."""
        pages = self.page_manager.list_pages(page_type=page_type)
        if not pages:
            return "No pages found."

        lines = [f"Pages ({len(pages)}):"]
        for page in pages:
            lines.append(f"  [{page.page_type}] {page.name}")
        return "\n".join(lines)

    def _fetch_url(self, url: str, title: Optional[str]) -> str:
        """Fetch a web URL."""
        try:
            fetcher = WebFetcher(download_images=True)
            fetched_title, markdown, images = fetcher.fetch(url)

            final_title = title or fetched_title

            # Download images
            if images:
                images_dir = self.wiki_path / "raw" / "images"
                url_to_local = fetcher.download_images(images, images_dir)
                markdown = fetcher.replace_image_urls(markdown, url_to_local)

            source = self.source_manager.create_source_file(
                source_type="article",
                title=final_title,
                content=markdown,
                source_url=url,
            )

            return f"Article fetched: {source.id}\nTitle: {source.title}"
        except ImportError:
            return "Error: scrapling not installed. Install with: uv sync --extra fetch"
        except Exception as e:
            return f"Error: {str(e)}"

    def _parse_pdf(self, file_path: str, title: Optional[str]) -> str:
        """Parse a PDF file."""
        try:
            pdf_path = Path(file_path).resolve()
            if not pdf_path.exists():
                return f"File not found: {file_path}"

            parser = PDFParser(extract_images=True)
            parsed_title, markdown, images = parser.parse(pdf_path)

            final_title = title or parsed_title

            # Save images
            if images:
                images_dir = self.wiki_path / "raw" / "images"
                saved_paths = parser.save_images(images, images_dir)

            source = self.source_manager.create_source_file(
                source_type="paper",
                title=final_title,
                content=markdown,
            )

            return f"PDF parsed: {source.id}\nTitle: {source.title}"
        except ImportError:
            return "Error: PyMuPDF not installed. Install with: uv sync --extra pdf"
        except Exception as e:
            return f"Error: {str(e)}"

    def _get_status(self) -> str:
        """Get wiki status."""
        manifest = self.storage.get_manifest()
        stats = self.index_manager.get_stats()

        # Get cache stats
        from .core import CacheManager
        cache_manager = CacheManager(self.wiki_path)
        cache_stats = cache_manager.get_stats()

        lines = [
            f"Wiki: {self.wiki_path}",
            "",
            "Statistics:",
            f"  Sources: {stats['sources']}",
            f"  Pages: {stats['pages']}",
            f"    Entities: {stats['entities']}",
            f"    Topics: {stats['topics']}",
            f"    Comparisons: {stats['comparisons']}",
            "",
            f"Cache: {cache_stats['total_entries']} cached sources",
            f"  Entities extracted: {cache_stats['total_entities_extracted']}",
            f"  Topics extracted: {cache_stats['total_topics_extracted']}",
            "",
            f"Last updated: {manifest.get('last_updated', 'N/A')}",
        ]
        return "\n".join(lines)

    def _graph_build(self) -> str:
        """Build knowledge graph."""
        try:
            self.graph.build()
            stats = self.graph.get_stats()
            return f"Graph built.\nNodes: {stats['nodes']}\nEdges: {stats['edges']}\nDensity: {stats['density']}"
        except ImportError:
            return "Error: NetworkX not installed. Install with: uv sync --extra graph"

    def _graph_neighbors(self, node_id: str, depth: int) -> str:
        """Get graph neighbors."""
        try:
            neighbors = self.graph.get_neighbors(node_id, depth)
            if not neighbors:
                return f"No neighbors found for: {node_id}"

            lines = [f"Neighbors of {node_id} (depth {depth}):"]
            for neighbor in neighbors:
                info = self.graph.get_node_info(neighbor)
                if info:
                    lines.append(f"  - {neighbor} ({info['type']})")
            return "\n".join(lines)
        except ImportError:
            return "Error: NetworkX not installed"

    def _graph_path(self, source: str, target: str) -> str:
        """Find path between nodes."""
        try:
            path = self.graph.find_path(source, target)
            if not path:
                return f"No path found between {source} and {target}"

            lines = [f"Path from {source} to {target}:"]
            for i, node in enumerate(path):
                lines.append(f"  {i + 1}. {node}")
            return "\n".join(lines)
        except ImportError:
            return "Error: NetworkX not installed"

    def _graph_hubs(self, limit: int) -> str:
        """Get hub nodes."""
        try:
            hubs = self.graph.get_hubs(limit)
            if not hubs:
                return "No hub nodes found."

            lines = [f"Top {len(hubs)} hub nodes:"]
            for hub in hubs:
                lines.append(f"  - {hub['id']} ({hub['connections']} connections, centrality: {hub['centrality']})")
            return "\n".join(lines)
        except ImportError:
            return "Error: NetworkX not installed"

    def _graph_orphans(self) -> str:
        """Get orphan nodes."""
        try:
            orphans = self.graph.get_orphans()
            if not orphans:
                return "No orphan nodes found."

            lines = [f"Orphan nodes ({len(orphans)}):"]
            for node in orphans:
                lines.append(f"  - {node}")
            return "\n".join(lines)
        except ImportError:
            return "Error: NetworkX not installed"

    def _lint(self, extended: bool = False, stale_days: int = 90) -> str:
        """Run lint checks.

        Args:
            extended: Run extended checks (stale info, conflicts, etc.)
            stale_days: Days threshold for stale info check
        """
        linter = WikiLinter(self.wiki_path)
        result = linter.lint(extended=extended, stale_days=stale_days)

        check_type = "Extended" if extended else "Core"
        lines = [
            f"Wiki Health Check ({check_type}): {'✓ Healthy' if result.is_healthy else '✗ Issues Found'}",
            "",
            f"Checked {result.pages_checked} pages, {result.sources_checked} sources",
            f"Found {len(result.issues)} issues ({len(result.errors)} errors, {len(result.warnings)} warnings)",
        ]

        if result.issues:
            lines.append("")
            lines.append("Issues:")
            for issue in result.issues[:20]:  # Limit to 20 issues
                lines.append(f"  [{issue.severity.value}] {issue.type.value}: {issue.message}")
                if issue.location:
                    lines.append(f"    Location: {issue.location}")
                if issue.suggestion:
                    lines.append(f"    Suggestion: {issue.suggestion}")

            if len(result.issues) > 20:
                lines.append(f"  ... and {len(result.issues) - 20} more issues")

        return "\n".join(lines)

    def _search(
        self,
        query: str,
        page_type: Optional[str] = None,
        limit: int = 10,
        semantic: bool = False,
    ) -> str:
        """Search wiki pages.

        Args:
            query: Search query
            page_type: Filter by page type
            limit: Maximum results
            semantic: Use semantic search
        """
        try:
            if semantic:
                from .wiki.search import SemanticSearchEngine
                engine = SemanticSearchEngine(self.wiki_path)
                if not engine.is_available():
                    return "Error: Semantic search requires sentence-transformers. Install with: uv sync --extra search"
            else:
                from .wiki.search import SearchEngine
                engine = SearchEngine(self.wiki_path)
        except ImportError as e:
            return f"Error: Search not available. {e}\nInstall with: uv sync --extra search"

        results = engine.search(query, page_type=page_type, limit=limit)

        if not results:
            return f"No results found for: {query}"

        lines = [f"Search results for '{query}' ({len(results)} found):", ""]

        for result in results:
            lines.append(f"  [{result.page_type}] {result.page_name}")
            lines.append(f"    Score: {result.score}")
            lines.append(f"    Title: {result.title}")
            if result.snippet:
                snippet = result.snippet[:100] + ("..." if len(result.snippet) > 100 else "")
                lines.append(f"    Snippet: {snippet}")
            lines.append("")

        return "\n".join(lines)

    def run(self) -> None:
        """Run the MCP server."""
        import asyncio
        from mcp.server.stdio import stdio_server

        async def run_server():
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    self.server.create_initialization_options(),
                )

        asyncio.run(run_server())


def create_mcp_server(wiki_path: Path) -> WikiMCPServer:
    """Create an MCP server instance."""
    return WikiMCPServer(wiki_path)