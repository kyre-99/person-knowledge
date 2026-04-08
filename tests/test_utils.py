"""Tests for shared utility functions.

These tests verify the behavior of pure utility functions that are used
across multiple modules. They should have no side effects and be easily
testable in isolation.
"""

import pytest
from pathlib import Path

from person_knowledge.utils import slugify, calculate_sha256, format_timestamp


class TestSlugify:
    """Tests for slugify function - converts text to URL-safe slugs."""

    def test_simple_text(self) -> None:
        """Simple text becomes lowercase with hyphens."""
        assert slugify("Hello World") == "hello-world"

    def test_already_lowercase(self) -> None:
        """Already lowercase text stays the same."""
        assert slugify("hello-world") == "hello-world"

    def test_special_characters_removed(self) -> None:
        """Special characters are removed."""
        assert slugify("Hello! @World#") == "hello-world"

    def test_multiple_spaces_become_single_hyphen(self) -> None:
        """Multiple spaces collapse to single hyphen."""
        assert slugify("Hello    World") == "hello-world"

    def test_underscores_preserved(self) -> None:
        """Underscores are preserved."""
        assert slugify("hello_world") == "hello_world"

    def test_numbers_preserved(self) -> None:
        """Numbers are preserved."""
        assert slugify("Article 2024") == "article-2024"

    def test_truncates_to_max_length(self) -> None:
        """Long text is truncated to max length."""
        long_text = "a" * 100
        result = slugify(long_text)
        assert len(result) == 50

    def test_custom_max_length(self) -> None:
        """Can specify custom max length."""
        result = slugify("hello world", max_length=5)
        assert result == "hello"

    def test_empty_string_returns_empty(self) -> None:
        """Empty string returns empty."""
        assert slugify("") == ""

    def test_only_special_chars_returns_empty(self) -> None:
        """String with only special chars returns empty."""
        assert slugify("!@#$%") == ""

    def test_chinese_characters_removed(self) -> None:
        """Non-ASCII characters are removed."""
        assert slugify("Hello 世界 World") == "hello-world"

    def test_leading_trailing_hyphens_removed(self) -> None:
        """Leading and trailing hyphens are removed."""
        assert slugify("-hello-world-") == "hello-world"

    def test_multiple_hyphens_collapsed(self) -> None:
        """Multiple consecutive hyphens become single."""
        assert slugify("hello--world") == "hello-world"


class TestCalculateSha256:
    """Tests for SHA256 hash calculation."""

    def test_simple_string(self) -> None:
        """Simple string produces consistent hash."""
        result = calculate_sha256("hello world")
        assert result == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"

    def test_empty_string(self) -> None:
        """Empty string produces valid hash."""
        result = calculate_sha256("")
        assert result == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_different_inputs_different_hashes(self) -> None:
        """Different inputs produce different hashes."""
        hash1 = calculate_sha256("input1")
        hash2 = calculate_sha256("input2")
        assert hash1 != hash2

    def test_same_input_same_hash(self) -> None:
        """Same input produces same hash."""
        assert calculate_sha256("test") == calculate_sha256("test")

    def test_unicode_content(self) -> None:
        """Unicode content is handled correctly."""
        result = calculate_sha256("你好世界")
        assert len(result) == 64  # SHA256 is 64 hex chars

    def test_large_content(self) -> None:
        """Large content is handled efficiently."""
        large_content = "x" * 1_000_000
        result = calculate_sha256(large_content)
        assert len(result) == 64


class TestFormatTimestamp:
    """Tests for timestamp formatting."""

    def test_format_with_date(self) -> None:
        """Formats date correctly."""
        from datetime import datetime
        dt = datetime(2024, 3, 15, 10, 30, 45)
        result = format_timestamp(dt)
        assert result == "2024-03-15"

    def test_format_current_date(self) -> None:
        """Formats current date when no argument."""
        result = format_timestamp()
        # Should be YYYY-MM-DD format
        assert len(result) == 10
        assert result[4] == "-"
        assert result[7] == "-"


class TestPathUtilities:
    """Tests for path-related utilities."""

    def test_ensure_directory_creates(self, temp_dir: Path) -> None:
        """ensure_directory creates directory if not exists."""
        from person_knowledge.utils import ensure_directory
        new_dir = temp_dir / "new" / "nested" / "dir"
        result = ensure_directory(new_dir)
        assert new_dir.exists()
        assert new_dir.is_dir()
        assert result == new_dir

    def test_ensure_directory_existing(self, temp_dir: Path) -> None:
        """ensure_directory returns existing directory."""
        from person_knowledge.utils import ensure_directory
        existing = temp_dir / "existing"
        existing.mkdir()
        result = ensure_directory(existing)
        assert result == existing


class TestYamlUtilities:
    """Tests for YAML-related utilities."""

    def test_parse_frontmatter_valid(self) -> None:
        """Parses valid YAML frontmatter."""
        from person_knowledge.utils import parse_frontmatter
        content = "---\ntitle: Test\n---\n\nBody content"
        fm, body = parse_frontmatter(content)
        assert fm == {"title": "Test"}
        assert body == "Body content"

    def test_parse_frontmatter_none(self) -> None:
        """Returns empty dict for content without frontmatter."""
        from person_knowledge.utils import parse_frontmatter
        content = "No frontmatter here"
        fm, body = parse_frontmatter(content)
        assert fm == {}
        assert body == content

    def test_parse_frontmatter_invalid_yaml(self) -> None:
        """Returns empty dict for invalid YAML."""
        from person_knowledge.utils import parse_frontmatter
        content = "---\ninvalid: [yaml\n---\nBody"
        fm, body = parse_frontmatter(content)
        assert fm == {}

    def test_format_frontmatter(self) -> None:
        """Formats dict as YAML frontmatter."""
        from person_knowledge.utils import format_frontmatter
        result = format_frontmatter({"title": "Test", "type": "article"})
        assert result.startswith("---\n")
        assert result.endswith("\n---")
        assert "title: Test" in result
        assert "type: article" in result