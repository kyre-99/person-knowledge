"""Tests for adapter interfaces.

These tests verify that adapter interfaces allow swapping implementations
for external dependencies (scrapling, pymupdf, networkx).

The goal is to make the core logic testable without requiring the actual
external libraries.
"""

import pytest
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from person_knowledge.adapters import (
    PDFReader,
    WebFetcherAdapter,
    GraphBackend,
    PDFPage,
    WebPage,
)


class TestPDFReader:
    """Tests for PDF reader adapter interface."""

    def test_interface_exists(self) -> None:
        """PDFReader interface should exist and be instantiable."""
        # Just check the interface exists
        assert PDFReader is not None

    def test_custom_implementation(self, temp_dir: Path) -> None:
        """Can create custom PDFReader implementation for testing."""

        class FakePDFReader(PDFReader):
            def read(self, path: Path) -> list[PDFPage]:
                return [
                    PDFPage(number=1, text="Fake page content"),
                    PDFPage(number=2, text="More fake content"),
                ]

            def get_title(self, path: Path) -> str:
                return "Fake Title"

        reader = FakePDFReader()
        pages = reader.read(temp_dir / "fake.pdf")

        assert len(pages) == 2
        assert pages[0].text == "Fake page content"
        assert pages[0].number == 1

    def test_extract_images_interface(self) -> None:
        """PDFReader should support image extraction."""

        class FakePDFReader(PDFReader):
            def read(self, path: Path) -> list[PDFPage]:
                return []

            def get_title(self, path: Path) -> str:
                return ""

            def extract_images(self, path: Path) -> list[tuple[str, bytes]]:
                return [
                    ("img1.png", b"fake image data"),
                    ("img2.jpg", b"more fake data"),
                ]

        reader = FakePDFReader()
        images = reader.extract_images(Path("fake.pdf"))

        assert len(images) == 2
        assert images[0][0] == "img1.png"


class TestWebFetcherAdapter:
    """Tests for web fetcher adapter interface."""

    def test_interface_exists(self) -> None:
        """WebFetcherAdapter interface should exist."""
        assert WebFetcherAdapter is not None

    def test_custom_implementation(self) -> None:
        """Can create custom WebFetcherAdapter for testing."""

        class FakeWebFetcher(WebFetcherAdapter):
            def fetch(self, url: str) -> WebPage:
                return WebPage(
                    url=url,
                    title="Fake Page",
                    content="# Fake Content\n\nThis is test content.",
                    images=[
                        ("https://example.com/img.jpg", b"fake image"),
                    ],
                )

        fetcher = FakeWebFetcher()
        page = fetcher.fetch("https://example.com")

        assert page.title == "Fake Page"
        assert "Fake Content" in page.content
        assert len(page.images) == 1

    def test_webpage_dataclass(self) -> None:
        """WebPage should be a simple data container."""
        page = WebPage(
            url="https://example.com",
            title="Test",
            content="Content",
            images=[],
        )

        assert page.url == "https://example.com"
        assert page.title == "Test"


class TestGraphBackend:
    """Tests for graph backend adapter interface."""

    def test_interface_exists(self) -> None:
        """GraphBackend interface should exist."""
        assert GraphBackend is not None

    def test_custom_implementation(self) -> None:
        """Can create custom GraphBackend for testing."""

        class FakeGraphBackend(GraphBackend):
            def __init__(self):
                self.nodes = {}
                self.edges = []

            def add_node(self, node_id: str, **attrs) -> None:
                self.nodes[node_id] = attrs

            def add_edge(self, source: str, target: str, **attrs) -> None:
                self.edges.append((source, target, attrs))

            def get_neighbors(self, node_id: str) -> list[str]:
                neighbors = []
                for s, t, _ in self.edges:
                    if s == node_id:
                        neighbors.append(t)
                    elif t == node_id:
                        neighbors.append(s)
                return neighbors

            def has_node(self, node_id: str) -> bool:
                return node_id in self.nodes

        graph = FakeGraphBackend()
        graph.add_node("a", type="entity")
        graph.add_node("b", type="concept")
        graph.add_edge("a", "b", relation="related")

        assert graph.has_node("a")
        assert graph.get_neighbors("a") == ["b"]


class TestAdapterIntegration:
    """Integration tests showing adapters enable testing."""

    def test_pdf_parser_with_fake_reader(self, temp_dir: Path) -> None:
        """PDF parsing logic can be tested with fake reader."""

        class FakePDFReader(PDFReader):
            def read(self, path: Path) -> list[PDFPage]:
                return [PDFPage(number=1, text="Title\n\nAbstract\n\nContent")]

            def get_title(self, path: Path) -> str:
                return "Test Paper"

        reader = FakePDFReader()
        pages = reader.read(temp_dir / "paper.pdf")

        # Can test page processing logic without pymupdf
        assert len(pages) == 1
        assert "Abstract" in pages[0].text

    def test_web_fetch_with_fake_fetcher(self) -> None:
        """Web fetching logic can be tested with fake fetcher."""

        class FakeWebFetcher(WebFetcherAdapter):
            def fetch(self, url: str) -> WebPage:
                return WebPage(
                    url=url,
                    title="Test Article",
                    content="# Test\n\nContent",
                    images=[],
                )

        fetcher = FakeWebFetcher()
        page = fetcher.fetch("https://example.com")

        # Can test content processing without scrapling
        assert page.title == "Test Article"


class TestPDFPage:
    """Tests for PDFPage dataclass."""

    def test_creation(self) -> None:
        """PDFPage can be created with required fields."""
        page = PDFPage(number=1, text="Content")
        assert page.number == 1
        assert page.text == "Content"

    def test_with_metadata(self) -> None:
        """PDFPage can have optional metadata."""
        page = PDFPage(
            number=1,
            text="Content",
            width=612,
            height=792,
        )
        assert page.width == 612
        assert page.height == 792