"""Tests for web fetcher module."""

from pathlib import Path
from unittest.mock import Mock, patch

from person_knowledge.fetch.web import WebFetcher, _slugify


class TestSlugify:
    """Tests for slugify helper."""

    def test_slugify_simple(self) -> None:
        """Test simple slugify."""
        assert _slugify("Hello World") == "hello-world"

    def test_slugify_special_chars(self) -> None:
        """Test slugify removes special chars."""
        assert _slugify("Test Article!") == "test-article"
        assert _slugify("Title with (parentheses)") == "title-with-parentheses"

    def test_slugify_truncates(self) -> None:
        """Test slugify truncates long titles."""
        long_title = "This is a very long title that should be truncated to fit the limit"
        result = _slugify(long_title)
        assert len(result) <= 50


class TestWebFetcher:
    """Tests for WebFetcher class."""

    def test_init_default(self) -> None:
        """Test default initialization."""
        fetcher = WebFetcher()
        assert fetcher.download_images is True

    def test_init_no_images(self) -> None:
        """Test initialization without image download."""
        fetcher = WebFetcher(download_images=False)
        assert fetcher.download_images is False

    def test_find_images(self) -> None:
        """Test finding images in mock element."""
        fetcher = WebFetcher()

        # Create mock element with images
        mock_element = Mock()
        mock_img1 = Mock()
        mock_img1.attr = Mock(return_value="https://example.com/img1.jpg")
        mock_img2 = Mock()
        mock_img2.attr = Mock(return_value="/relative/img2.png")

        mock_element.css = Mock(return_value=[mock_img1, mock_img2])

        images = fetcher._find_images(mock_element, "https://example.com/page")

        assert len(images) == 2
        # First image should have absolute URL
        assert images[0][0] == "https://example.com/img1.jpg"
        # Second image should be converted to absolute
        assert images[1][0] == "https://example.com/relative/img2.png"

    def test_replace_image_urls(self) -> None:
        """Test replacing image URLs."""
        fetcher = WebFetcher()

        markdown = "Here is an image: ![alt](https://example.com/img.jpg)"
        url_to_local = {"https://example.com/img.jpg": "/path/raw/images/img_abc123.jpg"}

        result = fetcher.replace_image_urls(markdown, url_to_local)

        assert "../images/img_abc123.jpg" in result
        assert "https://example.com/img.jpg" not in result

    @patch("person_knowledge.fetch.web.HAS_SCRAPLING", False)
    def test_fetch_without_scrapling(self) -> None:
        """Test that ImportError raised without scrapling."""
        fetcher = WebFetcher()

        try:
            fetcher.fetch("https://example.com")
            assert False, "Should have raised ImportError"
        except ImportError as e:
            assert "scrapling not installed" in str(e)