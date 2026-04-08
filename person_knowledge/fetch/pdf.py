"""PDF parsing module for academic papers."""

import hashlib
import re
from pathlib import Path
from typing import Optional

# PDF parsing imports - optional dependencies
try:
    import pymupdf  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False
    pymupdf = None

try:
    from marker import convert_single_pdf
    HAS_MARKER = True
except ImportError:
    HAS_MARKER = False
    convert_single_pdf = None


class PDFParser:
    """Parse PDF documents and convert to markdown."""

    def __init__(self, extract_images: bool = True):
        self.extract_images = extract_images

    def parse(self, pdf_path: Path) -> tuple[str, str, list[tuple[str, bytes]]]:
        """
        Parse a PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            tuple of (title, markdown_content, images)
            images is list of (filename, bytes) tuples
        """
        if HAS_PYMUPDF:
            return self._parse_with_pymupdf(pdf_path)
        else:
            raise ImportError(
                "PDF parsing requires PyMuPDF. Install with: uv add pymupdf"
            )

    def _parse_with_pymupdf(
        self, pdf_path: Path
    ) -> tuple[str, str, list[tuple[str, bytes]]]:
        """Parse PDF using PyMuPDF."""
        doc = pymupdf.open(pdf_path)
        images = []
        markdown_parts = []

        # Extract title from first page or metadata
        title = self._extract_title(doc)

        # Process each page
        for page_num, page in enumerate(doc):
            # Extract text
            text = page.get_text()

            # Convert to markdown-friendly format
            page_markdown = self._format_page_text(text, page_num + 1)
            markdown_parts.append(page_markdown)

            # Extract images if requested
            if self.extract_images:
                page_images = self._extract_page_images(page, page_num)
                images.extend(page_images)

        markdown = "\n\n".join(markdown_parts)
        doc.close()

        return title, markdown, images

    def _extract_title(self, doc) -> str:
        """Extract title from PDF metadata or first page."""
        # Try metadata first
        metadata = doc.metadata
        if metadata and metadata.get("title"):
            return metadata["title"]

        # Try first page heading
        if len(doc) > 0:
            first_page = doc[0]
            text = first_page.get_text()
            lines = text.strip().split("\n")
            if lines:
                # First non-empty line is often the title
                for line in lines[:5]:
                    clean = line.strip()
                    if clean and len(clean) > 3 and len(clean) < 200:
                        return clean

        return "Untitled Document"

    def _format_page_text(self, text: str, page_num: int) -> str:
        """Format page text as markdown."""
        # Add page marker
        parts = [f"\n---\n**Page {page_num}**\n\n"]

        lines = text.split("\n")
        in_paragraph = False

        for line in lines:
            line = line.strip()
            if not line:
                if in_paragraph:
                    parts.append("\n")
                    in_paragraph = False
                continue

            # Detect potential headings (short lines, often all caps or title case)
            if len(line) < 100 and not line.endswith("."):
                # Could be a heading
                if line.isupper() or (line[0].isupper() and sum(1 for c in line if c.isupper()) > len(line) * 0.5):
                    if in_paragraph:
                        parts.append("\n")
                    parts.append(f"\n## {line.title()}\n")
                    in_paragraph = False
                    continue

            # Regular text
            parts.append(line)
            parts.append(" ")
            in_paragraph = True

        return "".join(parts)

    def _extract_page_images(
        self, page, page_num: int
    ) -> list[tuple[str, bytes]]:
        """Extract images from a page."""
        images = []
        image_list = page.get_images()

        for img_index, img_info in enumerate(image_list):
            try:
                xref = img_info[0]
                base_image = page.parent.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image.get("ext", "png")

                # Generate filename
                filename = f"page{page_num}_img{img_index}.{ext}"
                images.append((filename, image_bytes))
            except Exception:
                continue

        return images

    def save_images(
        self,
        images: list[tuple[str, bytes]],
        output_dir: Path,
    ) -> list[str]:
        """Save extracted images to directory."""
        output_dir.mkdir(parents=True, exist_ok=True)
        saved_paths = []

        for filename, image_bytes in images:
            path = output_dir / filename
            path.write_bytes(image_bytes)
            saved_paths.append(str(path))

        return saved_paths


def parse_pdf(
    pdf_path: Path,
    output_dir: Path,
    images_dir: Optional[Path] = None,
) -> tuple[str, str]:
    """
    Parse a PDF and save markdown to output directory.

    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save markdown file
        images_dir: Directory to save images (default: output_dir/../images)

    Returns:
        tuple of (title, saved_file_path)
    """
    parser = PDFParser(extract_images=True)

    # Parse PDF
    title, markdown, images = parser.parse(pdf_path)

    # Determine images directory
    if images_dir is None:
        images_dir = output_dir.parent / "images"

    # Save images
    if images:
        saved_paths = parser.save_images(images, images_dir)
        # Update markdown with image references
        for i, (filename, _) in enumerate(images):
            old_ref = f"page*_img*.{filename.split('.')[-1]}"
            new_ref = f"../images/{filename}"
            # Simple replacement - could be improved
            pass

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