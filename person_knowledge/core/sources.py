"""Source management: registry, metadata, and file operations."""

import json
import hashlib
import yaml
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class Source:
    """Represents a source document in the wiki."""
    id: str
    source_type: str  # article, paper, note, docs
    title: str
    path: str  # relative path within wiki
    captured_at: str
    sha256: str
    source_url: Optional[str] = None
    tags: Optional[list[str]] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SourceRegistry:
    """Manages the sources.json registry."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.registry_path = wiki_path / "raw" / "sources.json"
        self._sources: list[Source] = []

    def load(self) -> list[Source]:
        """Load sources from registry."""
        if self.registry_path.exists():
            data = json.loads(self.registry_path.read_text())
            self._sources = [Source(**s) for s in data.get("sources", [])]
        return self._sources

    def save(self) -> None:
        """Save sources to registry."""
        data = {"sources": [s.to_dict() for s in self._sources]}
        self.registry_path.write_text(json.dumps(data, indent=2))

    def add(self, source: Source) -> Source:
        """Add a new source to registry."""
        if not self._sources:
            self.load()
        self._sources.append(source)
        self.save()
        return source

    def get(self, source_id: str) -> Optional[Source]:
        """Get a source by ID."""
        if not self._sources:
            self.load()
        for source in self._sources:
            if source.id == source_id:
                return source
        return None

    def get_by_sha256(self, sha256: str) -> Optional[Source]:
        """Get a source by SHA256 hash."""
        if not self._sources:
            self.load()
        for source in self._sources:
            if source.sha256 == sha256:
                return source
        return None

    def list(self, source_type: Optional[str] = None) -> list[Source]:
        """List sources, optionally filtered by type."""
        if not self._sources:
            self.load()
        if source_type:
            return [s for s in self._sources if s.source_type == source_type]
        return self._sources

    def count(self) -> int:
        """Count total sources."""
        if not self._sources:
            self.load()
        return len(self._sources)

    def next_id(self) -> str:
        """Generate next source ID."""
        count = self.count()
        return f"src_{count + 1:03d}"


class SourceManager:
    """Manages source file creation and metadata."""

    SOURCE_TYPE_DIRS = {
        "article": "articles",
        "paper": "papers",
        "note": "notes",
        "docs": "docs",
    }

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.raw_path = wiki_path / "raw"
        self.registry = SourceRegistry(wiki_path)

    def calculate_sha256(self, content: str) -> str:
        """Calculate SHA256 hash of content."""
        return hashlib.sha256(content.encode()).hexdigest()

    def calculate_file_sha256(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file content."""
        content = file_path.read_text()
        return self.calculate_sha256(content)

    def slugify(self, text: str) -> str:
        """Convert text to URL-safe slug for filename."""
        # Simple slugify: lowercase, replace spaces with dashes, remove special chars
        slug = text.lower()
        slug = slug.replace(" ", "-")
        # Remove characters that are not alphanumeric, dash, or underscore
        slug = "".join(c for c in slug if c.isalnum() or c in "-_")
        # Limit length
        return slug[:50]

    def create_source_file(
        self,
        source_type: str,
        title: str,
        content: str,
        source_url: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> Source:
        """Create a source file with proper frontmatter."""
        # Determine directory
        dir_name = self.SOURCE_TYPE_DIRS.get(source_type, "articles")
        source_dir = self.raw_path / dir_name

        # Generate filename and path
        slug = self.slugify(title)
        filename = f"{slug}.md"
        file_path = source_dir / filename

        # Calculate hash
        sha256 = self.calculate_sha256(content)

        # Check for duplicate
        existing = self.registry.get_by_sha256(sha256)
        if existing:
            return existing  # Skip duplicate

        # Create frontmatter
        frontmatter = {
            "source_type": source_type,
            "source_url": source_url,
            "title": title,
            "captured_at": datetime.now().strftime("%Y-%m-%d"),
            "tags": tags or [],
            "sha256": sha256,
        }

        # Combine frontmatter and content
        full_content = "---\n" + yaml.dump(frontmatter) + "---\n\n" + content

        # Write file
        file_path.write_text(full_content)

        # Create source record
        source_id = self.registry.next_id()
        source = Source(
            id=source_id,
            source_type=source_type,
            title=title,
            path=str(file_path.relative_to(self.wiki_path)),
            source_url=source_url,
            captured_at=frontmatter["captured_at"],
            sha256=sha256,
            tags=tags or [],
        )

        # Add to registry
        self.registry.add(source)

        return source

    def add_existing_file(
        self,
        file_path: Path,
        source_type: str,
        source_url: Optional[str] = None,
    ) -> Source:
        """Add an existing file as a source."""
        content = file_path.read_text()

        # Extract title from content or filename
        title = self._extract_title(content) or file_path.stem

        return self.create_source_file(
            source_type=source_type,
            title=title,
            content=content,
            source_url=source_url,
        )

    def _extract_title(self, content: str) -> Optional[str]:
        """Extract title from markdown content."""
        # Look for title in frontmatter
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                try:
                    fm = yaml.safe_load(parts[1])
                    if fm and "title" in fm:
                        return fm["title"]
                except yaml.YAMLError:
                    pass

        # Look for first heading
        for line in content.split("\n"):
            if line.startswith("# "):
                return line[2:].strip()

        return None

    def read_source(self, source_id: str) -> Optional[str]:
        """Read source file content by ID."""
        source = self.registry.get(source_id)
        if source:
            file_path = self.wiki_path / source.path
            if file_path.exists():
                return file_path.read_text()
        return None

    def parse_frontmatter(self, content: str) -> dict[str, Any]:
        """Parse YAML frontmatter from content."""
        if not content.startswith("---"):
            return {}

        parts = content.split("---", 2)
        if len(parts) < 3:
            return {}

        try:
            return yaml.safe_load(parts[1]) or {}
        except yaml.YAMLError:
            return {}