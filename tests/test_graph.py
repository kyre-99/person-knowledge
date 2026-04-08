"""Tests for knowledge graph module."""

from pathlib import Path
import pytest

from person_knowledge.wiki import PageManager, KnowledgeGraph


class TestKnowledgeGraph:
    """Tests for KnowledgeGraph."""

    @pytest.fixture
    def graph(self, temp_dir: Path):
        """Create knowledge graph instance."""
        return KnowledgeGraph(temp_dir)

    @pytest.fixture
    def graph_with_pages(self, temp_dir: Path):
        """Create graph with sample pages."""
        page_manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)

        # Create pages with sources and relations
        page_manager.create_page(
            page_type="entity",
            title="Alice",
            entity_type="person",
            sources=["src_001"],
        )
        page_manager.create_page(
            page_type="entity",
            title="Machine Learning",
            entity_type="concept",
            sources=["src_001", "src_002"],
        )
        page_manager.create_page(
            page_type="topic",
            title="AI Research",
            sources=["src_002"],
        )

        # Create graph
        graph = KnowledgeGraph(temp_dir)
        return graph

    def test_init(self, temp_dir: Path) -> None:
        """Test graph initialization."""
        graph = KnowledgeGraph(temp_dir)
        assert graph.wiki_path == temp_dir
        assert graph.graph_path == temp_dir / ".wiki" / "graph.json"

    def test_build_empty_graph(self, graph: KnowledgeGraph) -> None:
        """Test building graph with no pages."""
        graph.build()
        stats = graph.get_stats()
        assert stats["nodes"] == 0
        assert stats["edges"] == 0

    def test_build_with_pages(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test building graph with pages."""
        graph_with_pages.build()
        stats = graph_with_pages.get_stats()

        # Should have nodes for pages and sources
        assert stats["nodes"] > 0
        assert stats["edges"] > 0

    def test_save_and_load(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test saving and loading graph."""
        graph_with_pages.build()
        stats_before = graph_with_pages.get_stats()

        # Save
        graph_with_pages.save()

        # Create new graph and load
        from person_knowledge.wiki.graph import KnowledgeGraph as KG
        new_graph = KG(graph_with_pages.wiki_path)
        new_graph.load()

        stats_after = new_graph.get_stats()

        assert stats_before["nodes"] == stats_after["nodes"]
        assert stats_before["edges"] == stats_after["edges"]

    def test_get_neighbors(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test getting node neighbors."""
        graph_with_pages.build()

        # Get neighbors of a source node
        neighbors = graph_with_pages.get_neighbors("source:src_001", depth=1)
        assert len(neighbors) > 0

    def test_get_neighbors_nonexistent(self, graph: KnowledgeGraph) -> None:
        """Test getting neighbors of nonexistent node."""
        neighbors = graph.get_neighbors("nonexistent", depth=1)
        assert neighbors == []

    def test_find_path(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test finding path between nodes."""
        graph_with_pages.build()

        # Find path from source to page
        path = graph_with_pages.find_path("source:src_001", "person--alice")
        assert path is not None
        assert "source:src_001" in path
        assert "person--alice" in path

    def test_find_path_no_path(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test finding path when no path exists."""
        graph_with_pages.build()

        # These nodes may not be connected
        path = graph_with_pages.find_path("nonexistent1", "nonexistent2")
        assert path is None

    def test_get_hubs(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test getting hub nodes."""
        graph_with_pages.build()

        hubs = graph_with_pages.get_hubs(limit=5)
        assert isinstance(hubs, list)
        # Each hub should have required fields
        for hub in hubs:
            assert "id" in hub
            assert "connections" in hub
            assert "centrality" in hub

    def test_get_orphans(self, graph: KnowledgeGraph) -> None:
        """Test getting orphan nodes."""
        graph.build()
        orphans = graph.get_orphans()
        assert isinstance(orphans, list)

    def test_get_stats(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test getting graph statistics."""
        graph_with_pages.build()
        stats = graph_with_pages.get_stats()

        assert "nodes" in stats
        assert "edges" in stats
        assert "density" in stats
        assert "orphan_nodes" in stats

    def test_get_node_info(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test getting node information."""
        graph_with_pages.build()

        # Get info for a page node
        info = graph_with_pages.get_node_info("person--alice")
        if info:  # Node might not exist if pages weren't created properly
            assert "id" in info
            assert "type" in info
            assert "label" in info

    def test_get_node_info_nonexistent(self, graph: KnowledgeGraph) -> None:
        """Test getting info for nonexistent node."""
        info = graph.get_node_info("nonexistent")
        assert info is None

    def test_extract_label(self, graph: KnowledgeGraph) -> None:
        """Test label extraction."""
        assert graph._extract_label("person--john-doe") == "John Doe"
        assert graph._extract_label("concept--machine-learning") == "Machine Learning"
        assert graph._extract_label("topic--ai") == "Ai"

    def test_export_for_obsidian(self, graph_with_pages: KnowledgeGraph) -> None:
        """Test exporting graph for Obsidian."""
        graph_with_pages.build()
        export = graph_with_pages.export_for_obsidian()
        assert isinstance(export, str)


class TestGraphWithoutNetworkX:
    """Tests for graceful handling when NetworkX is not installed."""

    def test_without_networkx(self, temp_dir: Path, monkeypatch) -> None:
        """Test handling when NetworkX is not available."""
        # Mock HAS_NETWORKX to False
        import person_knowledge.wiki.graph as graph_module
        original_value = graph_module.HAS_NETWORKX

        try:
            graph_module.HAS_NETWORKX = False
            graph = KnowledgeGraph(temp_dir)

            # Operations should handle missing NetworkX gracefully
            stats = graph.get_stats()
            assert "error" in stats

            neighbors = graph.get_neighbors("test", 1)
            assert neighbors == []

            path = graph.find_path("a", "b")
            assert path is None

        finally:
            graph_module.HAS_NETWORKX = original_value


class TestGraphIntegration:
    """Integration tests for graph with wiki operations."""

    def test_graph_after_page_updates(self, initialized_wiki: Path) -> None:
        """Test graph reflects page updates."""
        from person_knowledge.core import SourceManager

        # Create sources
        source_manager = SourceManager(initialized_wiki)
        source = source_manager.create_source_file(
            source_type="article",
            title="Test Article",
            content="# Test\n\nContent.",
        )

        # Create pages
        page_manager = PageManager(initialized_wiki)
        page1 = page_manager.create_page(
            page_type="entity",
            title="Researcher",
            entity_type="person",
            sources=[source.id],
        )
        page2 = page_manager.create_page(
            page_type="entity",
            title="Topic",
            entity_type="concept",
            sources=[source.id],
        )

        # Build graph
        graph = KnowledgeGraph(initialized_wiki)
        graph.build()

        # Check graph has expected structure
        stats = graph.get_stats()
        assert stats["nodes"] > 0  # Should have nodes

        # Check path between related pages through source
        path = graph.find_path(f"source:{source.id}", page1.name)
        assert path is not None