"""SHA256-based cache system to avoid reprocessing sources.

Cache files are stored in .wiki/cache/{sha256_hash}.json.
Each cache entry tracks what was extracted from a source,
so unchanged sources don't need to be reprocessed.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class CacheEntry:
    """Represents a cache entry for a processed source."""
    source_path: str  # relative path within wiki
    source_hash: str  # SHA256 hash of source content
    extracted_at: str  # YYYY-MM-DD timestamp
    entities: Optional[list[str]] = None  # extracted entity names
    topics: Optional[list[str]] = None  # extracted topic names
    page_names: Optional[list[str]] = None  # created/updated wiki page names

    def __post_init__(self):
        if self.entities is None:
            self.entities = []
        if self.topics is None:
            self.topics = []
        if self.page_names is None:
            self.page_names = []

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CacheManager:
    """Manages SHA256 cache for source processing."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.cache_dir = wiki_path / ".wiki" / "cache"

    def initialize(self) -> None:
        """Create cache directory if it doesn't exist."""
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_file_path(self, sha256_hash: str) -> Path:
        """Get path for cache file."""
        return self.cache_dir / f"{sha256_hash}.json"

    def get(self, sha256_hash: str) -> Optional[CacheEntry]:
        """Get cache entry by SHA256 hash."""
        cache_file = self._cache_file_path(sha256_hash)

        if not cache_file.exists():
            return None

        try:
            data = json.loads(cache_file.read_text())
            return CacheEntry(**data)
        except (json.JSONDecodeError, TypeError):
            return None

    def save(self, entry: CacheEntry) -> None:
        """Save cache entry."""
        self.initialize()
        cache_file = self._cache_file_path(entry.source_hash)
        cache_file.write_text(json.dumps(entry.to_dict(), indent=2))

    def exists(self, sha256_hash: str) -> bool:
        """Check if cache entry exists."""
        return self._cache_file_path(sha256_hash).exists()

    def is_valid(self, sha256_hash: str, source_path: str) -> bool:
        """Check if cache entry is valid (matches source path)."""
        entry = self.get(sha256_hash)
        if entry is None:
            return False
        return entry.source_path == source_path

    def create_entry(
        self,
        source_path: str,
        source_hash: str,
        entities: list[str] = None,
        topics: list[str] = None,
        page_names: list[str] = None,
    ) -> CacheEntry:
        """Create a new cache entry."""
        return CacheEntry(
            source_path=source_path,
            source_hash=source_hash,
            extracted_at=datetime.now().strftime("%Y-%m-%d"),
            entities=entities or [],
            topics=topics or [],
            page_names=page_names or [],
        )

    def list_all(self) -> list[CacheEntry]:
        """List all cache entries."""
        if not self.cache_dir.exists():
            return []

        entries = []
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                data = json.loads(cache_file.read_text())
                entries.append(CacheEntry(**data))
            except (json.JSONDecodeError, TypeError):
                continue

        return entries

    def count(self) -> int:
        """Count total cache entries."""
        if not self.cache_dir.exists():
            return 0
        return len(list(self.cache_dir.glob("*.json")))

    def clear(self) -> int:
        """Clear all cache entries. Returns count of deleted entries."""
        if not self.cache_dir.exists():
            return 0

        count = 0
        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink()
            count += 1

        return count

    def get_stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        entries = self.list_all()

        total_entities = sum(len(e.entities) for e in entries)
        total_topics = sum(len(e.topics) for e in entries)
        total_pages = sum(len(e.page_names) for e in entries)

        return {
            "total_entries": len(entries),
            "total_entities_extracted": total_entities,
            "total_topics_extracted": total_topics,
            "total_pages_created": total_pages,
        }


class ProcessingCache:
    """High-level cache for source processing workflow.

    Integrates with SourceManager to check cache before processing,
    and update cache after processing.
    """

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.cache_manager = CacheManager(wiki_path)

    def check_source(self, source_hash: str, source_path: str) -> Optional[CacheEntry]:
        """Check if source needs processing.

        Returns:
            CacheEntry if source was already processed (skip processing)
            None if source needs processing
        """
        if not self.cache_manager.exists(source_hash):
            return None

        entry = self.cache_manager.get(source_hash)
        if entry and entry.source_path == source_path:
            # Cache matches, skip processing
            return entry

        # Cache exists but path mismatch, needs reprocessing
        return None

    def record_processing(
        self,
        source_path: str,
        source_hash: str,
        entities: list[str] = None,
        topics: list[str] = None,
        page_names: list[str] = None,
    ) -> CacheEntry:
        """Record that a source was processed.

        Creates or updates cache entry.
        """
        entry = self.cache_manager.create_entry(
            source_path=source_path,
            source_hash=source_hash,
            entities=entities,
            topics=topics,
            page_names=page_names,
        )
        self.cache_manager.save(entry)
        return entry

    def get_cached_entities(self, source_hash: str) -> list[str]:
        """Get entities that were extracted from a cached source."""
        entry = self.cache_manager.get(source_hash)
        return entry.entities if entry else []

    def get_cached_topics(self, source_hash: str) -> list[str]:
        """Get topics that were extracted from a cached source."""
        entry = self.cache_manager.get(source_hash)
        return entry.topics if entry else []