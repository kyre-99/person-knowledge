"""Tests for SHA256 cache system."""

import json
from pathlib import Path

from person_knowledge.core.cache import CacheManager, CacheEntry, ProcessingCache


class TestCacheEntry:
    """Tests for CacheEntry dataclass."""

    def test_create_entry(self) -> None:
        """Test creating a cache entry."""
        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="abc123",
            extracted_at="2026-04-08",
            entities=["John Doe", "Machine Learning"],
            topics=["AI Research"],
            page_names=["person--john-doe"],
        )

        assert entry.source_path == "raw/articles/test.md"
        assert entry.source_hash == "abc123"
        assert len(entry.entities) == 2
        assert len(entry.topics) == 1

    def test_entry_defaults(self) -> None:
        """Test entry with default values."""
        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="abc123",
            extracted_at="2026-04-08",
        )

        assert entry.entities == []
        assert entry.topics == []
        assert entry.page_names == []

    def test_entry_to_dict(self) -> None:
        """Test converting entry to dict."""
        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="abc123",
            extracted_at="2026-04-08",
            entities=["John Doe"],
            topics=["AI"],
        )

        data = entry.to_dict()

        assert data["source_path"] == "raw/articles/test.md"
        assert data["entities"] == ["John Doe"]


class TestCacheManager:
    """Tests for CacheManager."""

    def test_initialize_creates_directory(self, temp_dir: Path) -> None:
        """Test that initialize creates cache directory."""
        manager = CacheManager(temp_dir)

        manager.initialize()

        assert (temp_dir / ".wiki" / "cache").exists()

    def test_save_and_get_entry(self, temp_dir: Path) -> None:
        """Test saving and retrieving cache entry."""
        manager = CacheManager(temp_dir)

        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="abc123def456",
            extracted_at="2026-04-08",
            entities=["Entity1"],
            topics=["Topic1"],
        )

        manager.save(entry)

        # Retrieve entry
        retrieved = manager.get("abc123def456")

        assert retrieved is not None
        assert retrieved.source_path == "raw/articles/test.md"
        assert retrieved.entities == ["Entity1"]

    def test_get_nonexistent_entry(self, temp_dir: Path) -> None:
        """Test getting entry that doesn't exist."""
        manager = CacheManager(temp_dir)

        entry = manager.get("nonexistent_hash")

        assert entry is None

    def test_exists_check(self, temp_dir: Path) -> None:
        """Test checking if cache entry exists."""
        manager = CacheManager(temp_dir)

        # Initially doesn't exist
        assert not manager.exists("abc123")

        # Save entry
        entry = CacheEntry(
            source_path="test.md",
            source_hash="abc123",
            extracted_at="2026-04-08",
        )
        manager.save(entry)

        # Now exists
        assert manager.exists("abc123")

    def test_is_valid_check(self, temp_dir: Path) -> None:
        """Test cache validity check."""
        manager = CacheManager(temp_dir)

        # Save entry
        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="abc123",
            extracted_at="2026-04-08",
        )
        manager.save(entry)

        # Valid when path matches
        assert manager.is_valid("abc123", "raw/articles/test.md")

        # Invalid when path doesn't match
        assert not manager.is_valid("abc123", "raw/articles/other.md")

    def test_create_entry(self, temp_dir: Path) -> None:
        """Test creating a new entry."""
        manager = CacheManager(temp_dir)

        entry = manager.create_entry(
            source_path="raw/articles/test.md",
            source_hash="abc123",
            entities=["Entity1"],
            topics=["Topic1"],
        )

        assert entry.source_path == "raw/articles/test.md"
        assert entry.extracted_at  # Should have today's date

    def test_list_all_entries(self, temp_dir: Path) -> None:
        """Test listing all cache entries."""
        manager = CacheManager(temp_dir)

        # Create multiple entries
        for i in range(3):
            entry = CacheEntry(
                source_path=f"raw/articles/test{i}.md",
                source_hash=f"hash{i}",
                extracted_at="2026-04-08",
            )
            manager.save(entry)

        entries = manager.list_all()

        assert len(entries) == 3

    def test_count_entries(self, temp_dir: Path) -> None:
        """Test counting cache entries."""
        manager = CacheManager(temp_dir)

        assert manager.count() == 0

        # Add entries
        for i in range(5):
            entry = CacheEntry(
                source_path=f"test{i}.md",
                source_hash=f"hash{i}",
                extracted_at="2026-04-08",
            )
            manager.save(entry)

        assert manager.count() == 5

    def test_clear_cache(self, temp_dir: Path) -> None:
        """Test clearing all cache entries."""
        manager = CacheManager(temp_dir)

        # Add entries
        for i in range(3):
            entry = CacheEntry(
                source_path=f"test{i}.md",
                source_hash=f"hash{i}",
                extracted_at="2026-04-08",
            )
            manager.save(entry)

        count = manager.clear()

        assert count == 3
        assert manager.count() == 0

    def test_get_stats(self, temp_dir: Path) -> None:
        """Test getting cache statistics."""
        manager = CacheManager(temp_dir)

        # Add entries with various data
        entry1 = CacheEntry(
            source_path="test1.md",
            source_hash="hash1",
            extracted_at="2026-04-08",
            entities=["E1", "E2"],
            topics=["T1"],
            page_names=["P1"],
        )
        entry2 = CacheEntry(
            source_path="test2.md",
            source_hash="hash2",
            extracted_at="2026-04-08",
            entities=["E3"],
            topics=["T2", "T3"],
            page_names=["P2", "P3"],
        )
        manager.save(entry1)
        manager.save(entry2)

        stats = manager.get_stats()

        assert stats["total_entries"] == 2
        assert stats["total_entities_extracted"] == 3  # E1, E2, E3
        assert stats["total_topics_extracted"] == 3  # T1, T2, T3
        assert stats["total_pages_created"] == 3  # P1, P2, P3

    def test_corrupted_cache_file(self, temp_dir: Path) -> None:
        """Test handling corrupted cache file."""
        manager = CacheManager(temp_dir)
        manager.initialize()

        # Write corrupted JSON
        cache_file = temp_dir / ".wiki" / "cache" / "corrupted.json"
        cache_file.write_text("not valid json {")

        # Should return None for corrupted entry
        entry = manager.get("corrupted")
        assert entry is None

        # Should still work for other entries
        valid_entry = CacheEntry(
            source_path="valid.md",
            source_hash="valid_hash",
            extracted_at="2026-04-08",
        )
        manager.save(valid_entry)

        retrieved = manager.get("valid_hash")
        assert retrieved is not None


class TestProcessingCache:
    """Tests for ProcessingCache high-level interface."""

    def test_check_source_not_cached(self, temp_dir: Path) -> None:
        """Test checking source that isn't cached."""
        cache = ProcessingCache(temp_dir)

        result = cache.check_source("new_hash", "raw/articles/new.md")

        assert result is None  # Needs processing

    def test_check_source_cached(self, temp_dir: Path) -> None:
        """Test checking source that is cached."""
        cache = ProcessingCache(temp_dir)

        # Pre-populate cache
        entry = CacheEntry(
            source_path="raw/articles/test.md",
            source_hash="cached_hash",
            extracted_at="2026-04-08",
            entities=["Entity1"],
        )
        cache.cache_manager.save(entry)

        # Check same source
        result = cache.check_source("cached_hash", "raw/articles/test.md")

        assert result is not None
        assert result.entities == ["Entity1"]

    def test_check_source_path_mismatch(self, temp_dir: Path) -> None:
        """Test checking cached source with different path."""
        cache = ProcessingCache(temp_dir)

        # Cache entry for one path
        entry = CacheEntry(
            source_path="raw/articles/old.md",
            source_hash="same_hash",
            extracted_at="2026-04-08",
        )
        cache.cache_manager.save(entry)

        # Check different path with same hash
        result = cache.check_source("same_hash", "raw/articles/new.md")

        assert result is None  # Needs reprocessing

    def test_record_processing(self, temp_dir: Path) -> None:
        """Test recording processing results."""
        cache = ProcessingCache(temp_dir)

        entry = cache.record_processing(
            source_path="raw/articles/test.md",
            source_hash="new_hash",
            entities=["Entity1", "Entity2"],
            topics=["Topic1"],
            page_names=["person--entity1"],
        )

        assert entry.source_hash == "new_hash"
        assert len(entry.entities) == 2
        assert len(entry.page_names) == 1

        # Should be retrievable
        retrieved = cache.cache_manager.get("new_hash")
        assert retrieved is not None

    def test_get_cached_entities(self, temp_dir: Path) -> None:
        """Test getting entities from cached source."""
        cache = ProcessingCache(temp_dir)

        # Record processing
        cache.record_processing(
            source_path="test.md",
            source_hash="hash1",
            entities=["E1", "E2"],
            topics=["T1"],
        )

        entities = cache.get_cached_entities("hash1")

        assert entities == ["E1", "E2"]

    def test_get_cached_topics(self, temp_dir: Path) -> None:
        """Test getting topics from cached source."""
        cache = ProcessingCache(temp_dir)

        # Record processing
        cache.record_processing(
            source_path="test.md",
            source_hash="hash1",
            entities=["E1"],
            topics=["T1", "T2"],
        )

        topics = cache.get_cached_topics("hash1")

        assert topics == ["T1", "T2"]

    def test_get_cached_entities_not_found(self, temp_dir: Path) -> None:
        """Test getting entities from non-cached source."""
        cache = ProcessingCache(temp_dir)

        entities = cache.get_cached_entities("nonexistent")

        assert entities == []