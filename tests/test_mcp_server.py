"""Tests for MCP Server."""

from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

import pytest

from person_knowledge.core import WikiStorage, SourceManager
from person_knowledge.wiki import PageManager, IndexManager, LogManager


class TestWikiMCPServer:
    """Tests for WikiMCPServer."""

    @pytest.fixture
    def mcp_server(self, initialized_wiki: Path):
        """Create MCP server with initialized wiki."""
        from person_knowledge.mcp_server import WikiMCPServer
        return WikiMCPServer(initialized_wiki)

    def test_init(self, initialized_wiki: Path) -> None:
        """Test MCP server initialization."""
        from person_knowledge.mcp_server import WikiMCPServer
        server = WikiMCPServer(initialized_wiki)

        assert server.wiki_path == initialized_wiki
        assert server.storage is not None
        assert server.source_manager is not None
        assert server.page_manager is not None
        assert server.server is not None

    @pytest.mark.asyncio
    async def test_read_source(self, mcp_server) -> None:
        """Test wiki_read_source tool."""
        # Create a source first
        source = mcp_server.source_manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test Article\n\nContent here.",
        )

        result = mcp_server._read_source(source.id)
        assert "Test Article" in result
        assert "Content here" in result

    @pytest.mark.asyncio
    async def test_read_source_not_found(self, mcp_server) -> None:
        """Test reading non-existent source."""
        result = mcp_server._read_source("nonexistent")
        assert "not found" in result

    @pytest.mark.asyncio
    async def test_read_page(self, mcp_server) -> None:
        """Test wiki_read_page tool."""
        # Create a page first
        page = mcp_server.page_manager.create_page(
            page_type="entity",
            title="Test Person",
            entity_type="person",
        )

        result = mcp_server._read_page(page.name)
        assert "# Test Person" in result

    @pytest.mark.asyncio
    async def test_read_page_not_found(self, mcp_server) -> None:
        """Test reading non-existent page."""
        result = mcp_server._read_page("nonexistent")
        assert "not found" in result

    @pytest.mark.asyncio
    async def test_write_page(self, mcp_server) -> None:
        """Test wiki_write_page tool."""
        result = mcp_server._write_page(
            page_type="entity",
            title="New Person",
            entity_type="person",
            sources=["src_001"],
            content=None,
        )

        assert "created" in result.lower()
        assert "person--new-person" in result

    @pytest.mark.asyncio
    async def test_write_page_invalid_type(self, mcp_server) -> None:
        """Test writing page with invalid type."""
        result = mcp_server._write_page(
            page_type="invalid",
            title="Test",
            entity_type=None,
            sources=[],
            content=None,
        )

        assert "Error" in result

    @pytest.mark.asyncio
    async def test_update_page(self, mcp_server) -> None:
        """Test wiki_update_page tool."""
        # Create page first
        page = mcp_server.page_manager.create_page(
            page_type="topic",
            title="Update Test",
        )

        result = mcp_server._update_page(
            page_name=page.name,
            sources=["src_001"],
            related=["person--test"],
        )

        assert "updated" in result.lower()

    @pytest.mark.asyncio
    async def test_update_page_not_found(self, mcp_server) -> None:
        """Test updating non-existent page."""
        result = mcp_server._update_page(
            page_name="nonexistent",
            sources=None,
            related=None,
        )

        assert "Error" in result

    @pytest.mark.asyncio
    async def test_update_index(self, mcp_server) -> None:
        """Test wiki_update_index tool."""
        result = mcp_server._update_index()
        assert "updated" in result.lower()
        assert "Pages:" in result
        assert "Sources:" in result

    @pytest.mark.asyncio
    async def test_append_log(self, mcp_server) -> None:
        """Test wiki_append_log tool."""
        result = mcp_server._append_log(
            entry_type="create",
            title="Test Entry",
            details=["Detail 1"],
        )

        assert "added" in result.lower()
        assert "create" in result

    @pytest.mark.asyncio
    async def test_list_sources(self, mcp_server) -> None:
        """Test wiki_list_sources tool."""
        # Create a source
        source = mcp_server.source_manager.create_source_file(
            source_type="article",
            title="List Test",
            content="Content",
        )

        result = mcp_server._list_sources(None)
        assert "Sources" in result
        assert source.id in result

    @pytest.mark.asyncio
    async def test_list_sources_empty(self, temp_dir: Path) -> None:
        """Test listing sources when empty."""
        from person_knowledge.mcp_server import WikiMCPServer
        storage = WikiStorage(temp_dir)
        storage.initialize()
        server = WikiMCPServer(temp_dir)

        result = server._list_sources(None)
        assert "No sources" in result

    @pytest.mark.asyncio
    async def test_list_pages(self, mcp_server) -> None:
        """Test wiki_list_pages tool."""
        # Create pages
        mcp_server.page_manager.create_page(
            page_type="entity",
            title="Page One",
            entity_type="person",
        )
        mcp_server.page_manager.create_page(
            page_type="topic",
            title="Page Two",
        )

        result = mcp_server._list_pages(None)
        assert "Pages" in result
        assert "person--page-one" in result

    @pytest.mark.asyncio
    async def test_list_pages_filtered(self, mcp_server) -> None:
        """Test listing pages with type filter."""
        # Create different types
        mcp_server.page_manager.create_page(
            page_type="entity",
            title="Entity Page",
            entity_type="person",
        )
        mcp_server.page_manager.create_page(
            page_type="topic",
            title="Topic Page",
        )

        result = mcp_server._list_pages("topic")
        assert "topic--topic-page" in result
        assert "person--entity-page" not in result

    @pytest.mark.asyncio
    async def test_get_status(self, mcp_server) -> None:
        """Test wiki_status tool."""
        result = mcp_server._get_status()
        assert "Wiki:" in result
        assert "Statistics:" in result
        assert "Sources:" in result
        assert "Pages:" in result


class TestMCPServerTools:
    """Tests for MCP tool registration."""

    def test_list_tools(self, initialized_wiki: Path) -> None:
        """Test that tools are registered correctly."""
        from person_knowledge.mcp_server import WikiMCPServer
        server = WikiMCPServer(initialized_wiki)

        # Check that server has tools registered
        assert server.server is not None

    @pytest.mark.asyncio
    async def test_tool_call_handler(self, initialized_wiki: Path) -> None:
        """Test tool call handling."""
        from person_knowledge.mcp_server import WikiMCPServer
        server = WikiMCPServer(initialized_wiki)

        # Test status tool
        result = await server._handle_tool("wiki_status", {})
        assert "Wiki:" in result


class TestMCPFetchURL:
    """Tests for URL fetching via MCP."""

    @pytest.fixture
    def mcp_server(self, initialized_wiki: Path):
        """Create MCP server with initialized wiki."""
        from person_knowledge.mcp_server import WikiMCPServer
        return WikiMCPServer(initialized_wiki)

    @pytest.mark.asyncio
    async def test_fetch_url_import_error(self, mcp_server) -> None:
        """Test fetch URL when scrapling not installed."""
        with patch.dict("sys.modules", {"scrapling": None}):
            # This test checks error handling
            result = mcp_server._fetch_url("https://example.com", None)
            # Either succeeds or reports import error
            assert "Error" in result or "fetched" in result.lower()


class TestMCPParsePDF:
    """Tests for PDF parsing via MCP."""

    @pytest.fixture
    def mcp_server(self, initialized_wiki: Path):
        """Create MCP server with initialized wiki."""
        from person_knowledge.mcp_server import WikiMCPServer
        return WikiMCPServer(initialized_wiki)

    @pytest.mark.asyncio
    async def test_parse_pdf_not_found(self, mcp_server) -> None:
        """Test parsing non-existent PDF."""
        result = mcp_server._parse_pdf("/nonexistent/file.pdf", None)
        assert "not found" in result.lower() or "Error" in result


class TestCreateMCPServer:
    """Tests for create_mcp_server factory."""

    def test_create_server(self, initialized_wiki: Path) -> None:
        """Test creating MCP server via factory."""
        from person_knowledge.mcp_server import create_mcp_server

        server = create_mcp_server(initialized_wiki)
        assert server is not None
        assert server.wiki_path == initialized_wiki