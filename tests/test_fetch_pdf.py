"""Tests for PDF parser module."""

from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from person_knowledge.fetch.pdf import PDFParser, _slugify


class TestSlugify:
    """Tests for PDF slugify helper."""

    def test_slugify_simple(self) -> None:
        """Test simple slugify."""
        assert _slugify("Research Paper") == "research-paper"

    def test_slugify_special_chars(self) -> None:
        """Test slugify removes special chars."""
        assert _slugify("Paper: A Study!") == "paper-a-study"

    def test_slugify_truncates(self) -> None:
        """Test slugify truncates long titles."""
        long_title = "A Very Long Research Paper Title That Should Be Truncated"
        result = _slugify(long_title)
        assert len(result) <= 50


class TestPDFParser:
    """Tests for PDFParser class."""

    def test_init_default(self) -> None:
        """Test default initialization."""
        parser = PDFParser()
        assert parser.extract_images is True

    def test_init_no_images(self) -> None:
        """Test initialization without image extraction."""
        parser = PDFParser(extract_images=False)
        assert parser.extract_images is False

    @patch("person_knowledge.fetch.pdf.HAS_PYMUPDF", False)
    def test_parse_without_pymupdf(self, temp_dir: Path) -> None:
        """Test that ImportError raised without PyMuPDF."""
        parser = PDFParser()
        pdf_path = temp_dir / "test.pdf"
        pdf_path.write_bytes(b"fake pdf")

        try:
            parser.parse(pdf_path)
            assert False, "Should have raised ImportError"
        except ImportError as e:
            assert "PyMuPDF" in str(e)

    def test_format_page_text(self) -> None:
        """Test page text formatting."""
        parser = PDFParser()

        text = "Introduction\nThis is the introduction.\n\nMethods\nWe used methods."
        result = parser._format_page_text(text, 1)

        assert "Page 1" in result
        assert "Introduction" in result
        assert "Methods" in result

    def test_extract_title_from_metadata(self) -> None:
        """Test title extraction from metadata."""
        parser = PDFParser()

        mock_doc = Mock()
        mock_doc.metadata = {"title": "Test Paper Title"}
        mock_doc.__len__ = Mock(return_value=0)

        title = parser._extract_title(mock_doc)
        assert title == "Test Paper Title"

    def test_extract_title_from_first_page(self) -> None:
        """Test title extraction from first page."""
        parser = PDFParser()

        mock_doc = Mock()
        mock_doc.metadata = {}
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = Mock()
        mock_page.get_text = Mock(return_value="First Line Is Title\n\nOther content here")
        mock_doc.__getitem__ = Mock(return_value=mock_page)

        title = parser._extract_title(mock_doc)
        assert "First Line Is Title" in title

    def test_save_images(self, temp_dir: Path) -> None:
        """Test saving images to directory."""
        parser = PDFParser()

        images = [
            ("img1.png", b"fake image data 1"),
            ("img2.jpg", b"fake image data 2"),
        ]

        output_dir = temp_dir / "images"
        saved_paths = parser.save_images(images, output_dir)

        assert len(saved_paths) == 2
        assert (output_dir / "img1.png").exists()
        assert (output_dir / "img2.jpg").exists()