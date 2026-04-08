"""Adapter interfaces for external dependencies.

This module defines abstract interfaces for external dependencies like
scrapling (web fetching), pymupdf (PDF parsing), and networkx (graph).

These interfaces allow:
1. Swapping implementations (e.g., using a different PDF library)
2. Easy testing with fake/mock implementations
3. Decoupling core logic from external libraries

The pattern used is "ports and adapters" (also known as hexagonal architecture):
- Core logic depends only on these interfaces (ports)
- Real implementations (adapters) implement these interfaces
- Tests can use fake implementations

Usage:
    # In production code:
    from person_knowledge.adapters import get_pdf_reader
    reader = get_pdf_reader()  # Returns PyMuPDFReader if available
    pages = reader.read(path)

    # In tests:
    from person_knowledge.adapters import PDFReader, PDFPage

    class FakePDFReader(PDFReader):
        def read(self, path: Path) -> list[PDFPage]:
            return [PDFPage(number=1, text="test")]
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Protocol, runtime_checkable


# ============================================================================
# Data Classes - Simple containers for passing data
# ============================================================================

@dataclass
class PDFPage:
    """Represents a single page from a PDF document."""
    number: int
    text: str
    width: Optional[float] = None
    height: Optional[float] = None
    images: list[tuple[str, bytes]] = field(default_factory=list)


@dataclass
class WebPage:
    """Represents a fetched web page."""
    url: str
    title: str
    content: str  # Markdown content
    images: list[tuple[str, bytes]] = field(default_factory=list)


# ============================================================================
# Adapter Interfaces (Abstract Base Classes)
# ============================================================================

class PDFReader(ABC):
    """Abstract interface for PDF reading operations.

    Implementations:
    - PyMuPDFReader: Uses PyMuPDF library (real implementation)
    - FakePDFReader: Returns test data (for testing)
    """

    @abstractmethod
    def read(self, path: Path) -> list[PDFPage]:
        """Read all pages from a PDF file.

        Args:
            path: Path to PDF file

        Returns:
            List of PDFPage objects, one per page
        """
        pass

    @abstractmethod
    def get_title(self, path: Path) -> str:
        """Extract title from PDF metadata or first page.

        Args:
            path: Path to PDF file

        Returns:
            Extracted title or "Untitled Document"
        """
        pass

    def extract_images(self, path: Path) -> list[tuple[str, bytes]]:
        """Extract images from PDF.

        Args:
            path: Path to PDF file

        Returns:
            List of (filename, image_bytes) tuples
        """
        return []


class WebFetcherAdapter(ABC):
    """Abstract interface for web fetching operations.

    Implementations:
    - ScraplingFetcher: Uses Scrapling library (real implementation)
    - FakeWebFetcher: Returns test data (for testing)
    """

    @abstractmethod
    def fetch(self, url: str) -> WebPage:
        """Fetch a web page and convert to markdown.

        Args:
            url: URL to fetch

        Returns:
            WebPage with title, markdown content, and images
        """
        pass

    def download_images(
        self,
        images: list[tuple[str, bytes]],
        output_dir: Path,
    ) -> dict[str, str]:
        """Download images to output directory.

        Args:
            images: List of (url_or_name, image_bytes) tuples
            output_dir: Directory to save images

        Returns:
            Dict mapping original URL/name to local path
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        url_to_local = {}

        for i, (name_or_url, img_bytes) in enumerate(images):
            # Generate filename
            if name_or_url.startswith("http"):
                ext = name_or_url.split(".")[-1] if "." in name_or_url else "jpg"
                filename = f"img_{i}.{ext}"
            else:
                filename = name_or_url

            local_path = output_dir / filename
            local_path.write_bytes(img_bytes)
            url_to_local[name_or_url] = str(local_path)

        return url_to_local


class GraphBackend(ABC):
    """Abstract interface for graph operations.

    Implementations:
    - NetworkXBackend: Uses NetworkX library (real implementation)
    - FakeGraphBackend: Simple in-memory graph (for testing)
    """

    @abstractmethod
    def add_node(self, node_id: str, **attrs) -> None:
        """Add a node to the graph."""
        pass

    @abstractmethod
    def add_edge(self, source: str, target: str, **attrs) -> None:
        """Add an edge between two nodes."""
        pass

    @abstractmethod
    def get_neighbors(self, node_id: str) -> list[str]:
        """Get all neighbors of a node."""
        pass

    @abstractmethod
    def has_node(self, node_id: str) -> bool:
        """Check if a node exists."""
        pass

    def remove_node(self, node_id: str) -> None:
        """Remove a node from the graph."""
        pass

    def get_node_attrs(self, node_id: str) -> dict[str, Any]:
        """Get attributes of a node."""
        return {}

    def find_path(self, source: str, target: str) -> Optional[list[str]]:
        """Find shortest path between two nodes."""
        return None

    def get_all_nodes(self) -> list[str]:
        """Get all node IDs."""
        return []

    def get_all_edges(self) -> list[tuple[str, str, dict]]:
        """Get all edges as (source, target, attrs) tuples."""
        return []


# ============================================================================
# Real Implementations (Adapters for actual libraries)
# ============================================================================

class PyMuPDFReader(PDFReader):
    """PDF reader using PyMuPDF library."""

    def __init__(self):
        try:
            import pymupdf
            self.pymupdf = pymupdf
        except ImportError:
            raise ImportError("PyMuPDF not installed. Install with: uv sync --extra pdf")

    def read(self, path: Path) -> list[PDFPage]:
        """Read all pages from PDF using PyMuPDF."""
        doc = self.pymupdf.open(path)
        pages = []

        for page_num, page in enumerate(doc):
            text = page.get_text()
            pdf_page = PDFPage(
                number=page_num + 1,
                text=text,
            )
            pages.append(pdf_page)

        doc.close()
        return pages

    def get_title(self, path: Path) -> str:
        """Extract title from PDF metadata or first page."""
        doc = self.pymupdf.open(path)

        # Try metadata first
        if doc.metadata and doc.metadata.get("title"):
            doc.close()
            return doc.metadata["title"]

        # Try first page
        if len(doc) > 0:
            text = doc[0].get_text()
            lines = text.strip().split("\n")
            for line in lines[:5]:
                clean = line.strip()
                if clean and len(clean) > 3 and len(clean) < 200:
                    doc.close()
                    return clean

        doc.close()
        return "Untitled Document"

    def extract_images(self, path: Path) -> list[tuple[str, bytes]]:
        """Extract images from PDF."""
        doc = self.pymupdf.open(path)
        images = []

        for page_num, page in enumerate(doc):
            image_list = page.get_images()
            for img_index, img_info in enumerate(image_list):
                try:
                    xref = img_info[0]
                    base_image = page.parent.extract_image(xref)
                    image_bytes = base_image["image"]
                    ext = base_image.get("ext", "png")
                    filename = f"page{page_num}_img{img_index}.{ext}"
                    images.append((filename, image_bytes))
                except Exception:
                    continue

        doc.close()
        return images


class NetworkXBackend(GraphBackend):
    """Graph backend using NetworkX library."""

    def __init__(self):
        try:
            import networkx as nx
            self.nx = nx
            self.graph = nx.DiGraph()
        except ImportError:
            raise ImportError("NetworkX not installed. Install with: uv sync --extra graph")

    def add_node(self, node_id: str, **attrs) -> None:
        self.graph.add_node(node_id, **attrs)

    def add_edge(self, source: str, target: str, **attrs) -> None:
        self.graph.add_edge(source, target, **attrs)

    def get_neighbors(self, node_id: str) -> list[str]:
        neighbors = set()
        for n in self.graph.predecessors(node_id):
            neighbors.add(n)
        for n in self.graph.successors(node_id):
            neighbors.add(n)
        return list(neighbors)

    def has_node(self, node_id: str) -> bool:
        return self.graph.has_node(node_id)

    def remove_node(self, node_id: str) -> None:
        self.graph.remove_node(node_id)

    def get_node_attrs(self, node_id: str) -> dict[str, Any]:
        return dict(self.graph.nodes[node_id])

    def find_path(self, source: str, target: str) -> Optional[list[str]]:
        try:
            return list(self.nx.shortest_path(self.graph, source, target))
        except (self.nx.NetworkXNoPath, self.nx.NodeNotFound):
            return None

    def get_all_nodes(self) -> list[str]:
        return list(self.graph.nodes())

    def get_all_edges(self) -> list[tuple[str, str, dict]]:
        return [(s, t, dict(d)) for s, t, d in self.graph.edges(data=True)]


# ============================================================================
# Factory Functions - Get the right implementation
# ============================================================================

def get_pdf_reader() -> PDFReader:
    """Get a PDF reader implementation.

    Returns PyMuPDFReader if available, otherwise raises ImportError.
    """
    return PyMuPDFReader()


def get_graph_backend() -> GraphBackend:
    """Get a graph backend implementation.

    Returns NetworkXBackend if available, otherwise raises ImportError.
    """
    return NetworkXBackend()


__all__ = [
    "PDFPage",
    "WebPage",
    "PDFReader",
    "WebFetcherAdapter",
    "GraphBackend",
    "PyMuPDFReader",
    "NetworkXBackend",
    "get_pdf_reader",
    "get_graph_backend",
]