"""Knowledge graph construction and querying using NetworkX."""

import json
from pathlib import Path
from typing import Any, Optional

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False
    nx = None

from .page import PageRegistry, WikiPage
from person_knowledge.core.sources import SourceRegistry


class KnowledgeGraph:
    """Manages knowledge graph using NetworkX."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.graph_path = wiki_path / ".wiki" / "graph.json"
        self.page_registry = PageRegistry(wiki_path)
        self.source_registry = SourceRegistry(wiki_path)

        # NetworkX graph
        if HAS_NETWORKX:
            self.graph = nx.DiGraph()
        else:
            self.graph = None

    def build(self) -> None:
        """Build graph from wiki pages and sources."""
        if not HAS_NETWORKX:
            raise ImportError("NetworkX not installed. Install with: uv sync --extra graph")

        # Clear existing graph
        self.graph.clear()

        # Add pages as nodes
        pages = self.page_registry.load()
        for page in pages:
            self.graph.add_node(
                page.name,
                type=page.page_type,
                entity_type=page.entity_type,
                label=self._extract_label(page.name),
                sources=len(page.sources),
            )

            # Add edges from sources
            for source_id in page.sources:
                # Create edge from source to page
                source_node = f"source:{source_id}"
                self.graph.add_node(
                    source_node,
                    type="source",
                    label=source_id,
                    sources=0,
                )
                self.graph.add_edge(source_node, page.name, relation="references")

            # Add edges for related pages
            for related_name in (page.related or []):
                if self.graph.has_node(related_name):
                    self.graph.add_edge(page.name, related_name, relation="related")

        # Save graph
        self.save()

    def _extract_label(self, name: str) -> str:
        """Extract human-readable label from page name."""
        # Remove prefix (e.g., "person--" -> "")
        if "--" in name:
            return name.split("--", 1)[1].replace("-", " ").title()
        return name.replace("-", " ").title()

    def save(self) -> None:
        """Save graph to graph.json."""
        if not HAS_NETWORKX:
            return

        nodes = []
        for node, data in self.graph.nodes(data=True):
            nodes.append({
                "id": node,
                "type": data.get("type", "unknown"),
                "entity_type": data.get("entity_type"),
                "label": data.get("label", node),
                "sources": data.get("sources", 0),
            })

        edges = []
        for source, target, data in self.graph.edges(data=True):
            edges.append({
                "source": source,
                "target": target,
                "relation": data.get("relation", "connected"),
            })

        data = {"nodes": nodes, "edges": edges}
        self.graph_path.parent.mkdir(parents=True, exist_ok=True)
        self.graph_path.write_text(json.dumps(data, indent=2))

    def load(self) -> None:
        """Load graph from graph.json."""
        if not HAS_NETWORKX:
            return

        if not self.graph_path.exists():
            return

        data = json.loads(self.graph_path.read_text())
        self.graph.clear()

        # Add nodes
        for node in data.get("nodes", []):
            self.graph.add_node(
                node["id"],
                type=node.get("type", "unknown"),
                entity_type=node.get("entity_type"),
                label=node.get("label", node["id"]),
                sources=node.get("sources", 0),
            )

        # Add edges
        for edge in data.get("edges", []):
            self.graph.add_edge(
                edge["source"],
                edge["target"],
                relation=edge.get("relation", "connected"),
            )

    def get_neighbors(self, node_id: str, depth: int = 1) -> list[str]:
        """Get neighboring nodes up to specified depth."""
        if not HAS_NETWORKX or not self.graph.has_node(node_id):
            return []

        neighbors = set()

        # BFS to find neighbors
        current_level = {node_id}
        visited = {node_id}

        for _ in range(depth):
            next_level = set()
            for node in current_level:
                # Get predecessors and successors
                for neighbor in self.graph.predecessors(node):
                    if neighbor not in visited:
                        neighbors.add(neighbor)
                        next_level.add(neighbor)
                        visited.add(neighbor)
                for neighbor in self.graph.successors(node):
                    if neighbor not in visited:
                        neighbors.add(neighbor)
                        next_level.add(neighbor)
                        visited.add(neighbor)
            current_level = next_level

        return list(neighbors)

    def find_path(self, source: str, target: str) -> Optional[list[str]]:
        """Find shortest path between two nodes."""
        if not HAS_NETWORKX:
            return None

        if not self.graph.has_node(source) or not self.graph.has_node(target):
            return None

        try:
            path = nx.shortest_path(self.graph, source, target)
            return list(path)
        except nx.NetworkXNoPath:
            return None

    def get_hubs(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get hub nodes (highly connected nodes)."""
        if not HAS_NETWORKX:
            return []

        # Calculate degree centrality
        centrality = nx.degree_centrality(self.graph)

        # Sort by centrality
        sorted_nodes = sorted(centrality.items(), key=lambda x: x[1], reverse=True)

        hubs = []
        for node, score in sorted_nodes[:limit]:
            data = self.graph.nodes[node]
            hubs.append({
                "id": node,
                "label": data.get("label", node),
                "type": data.get("type", "unknown"),
                "connections": self.graph.degree(node),
                "centrality": round(score, 3),
            })

        return hubs

    def get_orphans(self) -> list[str]:
        """Get orphan nodes (no connections)."""
        if not HAS_NETWORKX:
            return []

        orphans = []
        for node in self.graph.nodes():
            if self.graph.degree(node) == 0:
                orphans.append(node)

        return orphans

    def get_stats(self) -> dict[str, Any]:
        """Get graph statistics."""
        if not HAS_NETWORKX:
            return {"error": "NetworkX not installed"}

        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "density": round(nx.density(self.graph), 4) if self.graph.number_of_nodes() > 1 else 0,
            "orphan_nodes": len(self.get_orphans()),
        }

    def get_node_info(self, node_id: str) -> Optional[dict[str, Any]]:
        """Get detailed information about a node."""
        if not HAS_NETWORKX or not self.graph.has_node(node_id):
            return None

        data = self.graph.nodes[node_id]
        predecessors = list(self.graph.predecessors(node_id))
        successors = list(self.graph.successors(node_id))

        return {
            "id": node_id,
            "type": data.get("type", "unknown"),
            "entity_type": data.get("entity_type"),
            "label": data.get("label", node_id),
            "sources": data.get("sources", 0),
            "incoming_edges": len(predecessors),
            "outgoing_edges": len(successors),
            "predecessors": predecessors,
            "successors": successors,
        }

    def export_for_obsidian(self) -> str:
        """Export graph in Obsidian-compatible format for Graph View."""
        if not HAS_NETWORKX:
            return ""

        # Export as simple edge list
        lines = []
        for source, target, data in self.graph.edges(data=True):
            lines.append(f"{source} -> {target}")

        return "\n".join(lines)