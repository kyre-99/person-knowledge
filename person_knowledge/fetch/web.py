"""Web page fetching using Scrapling."""

import re
import hashlib
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse

try:
    from scrapling import Fetcher, StealthyFetcher
    HAS_SCRAPLING = True
except ImportError:
    HAS_SCRAPLING = False
    Fetcher = None
    StealthyFetcher = None


class WebFetcher:
    """Fetches web pages and converts to markdown."""

    def __init__(self, download_images: bool = True):
        self.download_images = download_images
        self._fetcher = None

    def _get_fetcher(self):
        """Get or create fetcher instance."""
        if not HAS_SCRAPLING:
            raise ImportError("scrapling not installed. Run: uv sync --extra fetch")
        if self._fetcher is None:
            # Use StealthyFetcher for better anti-bot handling
            self._fetcher = StealthyFetcher(auto_match=True)
        return self._fetcher

    def fetch(self, url: str) -> tuple[str, str, list[tuple[str, str]]]:
        """
        Fetch a web page and extract content.

        Returns:
            tuple of (title, markdown_content, image_list)
            image_list is list of (original_url, local_filename) tuples
        """
        fetcher = self._get_fetcher()
        response = fetcher.get(url)

        # Get title
        title = response.title or "Untitled Page"

        # Get main content
        # Scrapling's auto_match finds the main content area
        main_content = response

        # Convert to markdown
        markdown = self._html_to_markdown(response, url)

        # Find images
        images = self._find_images(response, url)

        return title, markdown, images

    def _html_to_markdown(self, element, base_url: str) -> str:
        """Convert HTML element to markdown."""
        # Scrapling has built-in markdown conversion
        # We'll use a simple approach here
        markdown_parts = []

        # Get text content with structure
        # Try to find article/main content
        main = element.css_first('article, main, .content, .post, .article')

        if main:
            content_element = main
        else:
            # Use body if no main content area found
            content_element = element

        # Extract headings
        for heading in content_element.css('h1, h2, h3, h4, h5, h6'):
            level = int(heading.tag[1])  # h1 -> 1, h2 -> 2, etc.
            text = heading.text.strip()
            if text:
                markdown_parts.append(f"\n{'#' * level} {text}\n")

        # Extract paragraphs
        for para in content_element.css('p'):
            text = para.text.strip()
            if text:
                markdown_parts.append(f"\n{text}\n")

        # Extract code blocks
        for code in content_element.css('pre, code'):
            text = code.text.strip()
            if text:
                markdown_parts.append(f"\n```\n{text}\n```\n")

        # Extract lists
        for list_elem in content_element.css('ul, ol'):
            is_ordered = list_elem.tag == 'ol'
            for i, item in enumerate(list_elem.css('li'), 1):
                text = item.text.strip()
                if text:
                    prefix = f"{i}." if is_ordered else "-"
                    markdown_parts.append(f"{prefix} {text}")

        # Extract links
        for link in content_element.css('a'):
            href = link.attr('href')
            text = link.text.strip()
            if href and text:
                # Convert relative URLs to absolute
                abs_url = urljoin(base_url, href)
                markdown_parts.append(f"[{text}]({abs_url})")

        # If nothing extracted, use the page text directly
        if not markdown_parts:
            text = element.text.strip()
            if text:
                markdown_parts.append(text)

        return "\n".join(markdown_parts)

    def _find_images(self, element, base_url: str) -> list[tuple[str, str]]:
        """Find images in the page and prepare for download."""
        images = []

        for img in element.css('img'):
            src = img.attr('src')
            if not src:
                continue

            # Convert relative URLs to absolute
            abs_url = urljoin(base_url, src)

            # Generate local filename
            # Use URL hash + extension
            parsed = urlparse(abs_url)
            path = parsed.path
            ext = Path(path).suffix or '.jpg'

            # Create unique filename from URL
            url_hash = hashlib.md5(abs_url.encode()).hexdigest()[:8]
            filename = f"img_{url_hash}{ext}"

            images.append((abs_url, filename))

        return images

    def download_images(
        self,
        images: list[tuple[str, str]],
        output_dir: Path,
    ) -> dict[str, str]:
        """
        Download images to output directory.

        Returns:
            dict mapping original URL to local path
        """
        import requests

        output_dir.mkdir(parents=True, exist_ok=True)
        url_to_local = {}

        for url, filename in images:
            local_path = output_dir / filename

            # Skip if already exists
            if local_path.exists():
                url_to_local[url] = str(local_path)
                continue

            try:
                response = requests.get(url, timeout=10)
                response.raise_for_status()
                local_path.write_bytes(response.content)
                url_to_local[url] = str(local_path)
            except Exception as e:
                # Log error but continue
                print(f"Failed to download {url}: {e}")

        return url_to_local

    def replace_image_urls(
        self,
        markdown: str,
        url_to_local: dict[str, str],
        images_dir: str = "raw/images",
    ) -> str:
        """Replace image URLs in markdown with local paths."""
        for url, local_path in url_to_local.items():
            # Create relative path reference
            # Assuming markdown file is in raw/articles/ or similar
            relative_path = f"../images/{Path(local_path).name}"
            markdown = markdown.replace(url, relative_path)

        return markdown


def fetch_url(
    url: str,
    output_dir: Path,
    images_dir: Optional[Path] = None,
) -> tuple[str, str]:
    """
    Fetch a URL and save to output directory.

    Args:
        url: URL to fetch
        output_dir: Directory to save markdown file
        images_dir: Directory to save images (default: output_dir/../images)

    Returns:
        tuple of (title, saved_file_path)
    """
    fetcher = WebFetcher(download_images=True)

    # Fetch content
    title, markdown, images = fetcher.fetch(url)

    # Determine images directory
    if images_dir is None:
        images_dir = output_dir.parent / "images"

    # Download images
    url_to_local = fetcher.download_images(images, images_dir)

    # Replace URLs with local paths
    markdown = fetcher.replace_image_urls(markdown, url_to_local)

    # Generate filename from title
    slug = _slugify(title)
    filename = f"{slug}.md"
    file_path = output_dir / filename

    # Write file
    file_path.write_text(markdown)

    return title, str(file_path)


def _slugify(text: str) -> str:
    """Convert text to URL-safe slug."""
    slug = text.lower()
    slug = slug.replace(" ", "-")
    slug = "".join(c for c in slug if c.isalnum() or c in "-_")
    return slug[:50]