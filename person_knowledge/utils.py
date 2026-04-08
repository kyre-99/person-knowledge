"""Shared utility functions used across the codebase.

This module contains pure functions with no side effects, making them
easy to test in isolation. These utilities are used by multiple modules
to avoid code duplication.
"""

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml


def slugify(text: str, max_length: int = 50) -> str:
    """
    Convert text to a URL-safe slug.

    Rules:
    - Lowercase all characters
    - Replace spaces with hyphens
    - Remove special characters (keep alphanumeric, hyphens, underscores)
    - Collapse multiple hyphens to single
    - Remove leading/trailing hyphens
    - Truncate to max_length

    Args:
        text: Input text to slugify
        max_length: Maximum length of output (default 50)

    Returns:
        URL-safe slug string

    Examples:
        >>> slugify("Hello World")
        'hello-world'
        >>> slugify("Article 2024!")
        'article-2024'
    """
    if not text:
        return ""

    # Lowercase
    slug = text.lower()

    # Replace spaces with hyphens
    slug = slug.replace(" ", "-")

    # Keep only ASCII alphanumeric, hyphens, and underscores
    slug = "".join(c for c in slug if c.isascii() and (c.isalnum() or c in "-_"))

    # Collapse multiple hyphens to single
    slug = re.sub(r"-+", "-", slug)

    # Remove leading/trailing hyphens
    slug = slug.strip("-")

    # Truncate to max length
    if len(slug) > max_length:
        slug = slug[:max_length]

    # Remove trailing hyphen after truncation
    slug = slug.rstrip("-")

    return slug


def calculate_sha256(content: str) -> str:
    """
    Calculate SHA256 hash of string content.

    Args:
        content: String content to hash

    Returns:
        Hexadecimal SHA256 hash string (64 characters)

    Examples:
        >>> calculate_sha256("hello world")
        'b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9'
    """
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Format datetime as YYYY-MM-DD string.

    Args:
        dt: Datetime to format (default: current time)

    Returns:
        Date string in YYYY-MM-DD format

    Examples:
        >>> from datetime import datetime
        >>> format_timestamp(datetime(2024, 3, 15))
        '2024-03-15'
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d")


def ensure_directory(path: Path) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to ensure

    Returns:
        The same path (for chaining)

    Examples:
        >>> from pathlib import Path
        >>> ensure_directory(Path("/tmp/mydir"))
        PosixPath('/tmp/mydir')
    """
    path.mkdir(parents=True, exist_ok=True)
    return path


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """
    Parse YAML frontmatter from markdown content.

    Frontmatter is delimited by --- at start and end of the file.
    Returns empty dict if no valid frontmatter found.

    Args:
        content: Markdown content potentially with frontmatter

    Returns:
        Tuple of (frontmatter_dict, body_content)

    Examples:
        >>> parse_frontmatter("---\\ntitle: Test\\n---\\nBody")
        ({'title': 'Test'}, 'Body')
    """
    if not content.startswith("---"):
        return {}, content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content

    try:
        frontmatter = yaml.safe_load(parts[1]) or {}
        body = parts[2].strip()
        return frontmatter, body
    except yaml.YAMLError:
        return {}, content


def format_frontmatter(data: dict[str, Any]) -> str:
    """
    Format dict as YAML frontmatter block.

    Args:
        data: Dictionary to format as frontmatter

    Returns:
        YAML frontmatter string with --- delimiters

    Examples:
        >>> format_frontmatter({"title": "Test"})
        '---\\ntitle: Test\\n---'
    """
    yaml_content = yaml.dump(data, default_flow_style=False, sort_keys=False)
    return f"---\n{yaml_content}---".rstrip()


def generate_id(prefix: str, count: int, width: int = 3) -> str:
    """
    Generate a sequential ID with prefix.

    Args:
        prefix: ID prefix (e.g., "src", "page")
        count: Sequential number
        width: Zero-padding width (default 3)

    Returns:
        ID string like "src_001"

    Examples:
        >>> generate_id("src", 1)
        'src_001'
        >>> generate_id("page", 42, width=4)
        'page_0042'
    """
    return f"{prefix}_{count:0{width}d}"


def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """
    Truncate text to max length with suffix.

    Args:
        text: Text to truncate
        max_length: Maximum length including suffix
        suffix: Suffix to append when truncated

    Returns:
        Truncated text or original if within limit
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def extract_title(content: str) -> Optional[str]:
    """
    Extract title from markdown content.

    Looks for title in order:
    1. First # heading
    2. Frontmatter title field

    Args:
        content: Markdown content

    Returns:
        Extracted title or None
    """
    # Try frontmatter first
    fm, body = parse_frontmatter(content)
    if fm.get("title"):
        return fm["title"]

    # Try first heading
    for line in content.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()

    return None


def obsidian_link(target: str, alias: Optional[str] = None) -> str:
    """
    Create an Obsidian-style wiki link.

    Args:
        target: Link target (page name or path)
        alias: Optional display alias

    Returns:
        Wiki link string like [[target]] or [[target|alias]]

    Examples:
        >>> obsidian_link("person--john")
        '[[person--john]]'
        >>> obsidian_link("person--john", "John")
        '[[person--john|John]]'
    """
    if alias:
        return f"[[{target}|{alias}]]"
    return f"[[{target}]]"