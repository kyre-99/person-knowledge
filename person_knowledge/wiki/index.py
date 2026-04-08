"""Wiki index management: index.md generation and updates."""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from person_knowledge.core.sources import SourceRegistry
from .page import PageRegistry


class IndexManager:
    """Manages wiki index.md file."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.wiki_content_path = wiki_path / "wiki"
        self.index_path = self.wiki_content_path / "index.md"
        self.page_registry = PageRegistry(wiki_path)
        self.source_registry = SourceRegistry(wiki_path)

    def update(self) -> None:
        """Update index.md with current wiki state."""
        # Ensure directory exists
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        # Load fresh data from disk
        pages = self.page_registry.load()
        sources = self.source_registry.load()

        # Group pages by type
        entities = [p for p in pages if p.page_type == "entity"]
        topics = [p for p in pages if p.page_type == "topic"]
        comparisons = [p for p in pages if p.page_type == "comparison"]

        # Group entities by entity_type
        entity_groups: dict[str, list[Any]] = {
            "people": [],
            "concepts": [],
            "organizations": [],
            "places": [],
        }
        for entity in entities:
            if entity.entity_type == "person":
                entity_groups["people"].append(entity)
            elif entity.entity_type == "concept":
                entity_groups["concepts"].append(entity)
            elif entity.entity_type == "org":
                entity_groups["organizations"].append(entity)
            elif entity.entity_type == "place":
                entity_groups["places"].append(entity)

        # Generate content
        content = self._generate_content(
            entity_groups=entity_groups,
            topics=topics,
            comparisons=comparisons,
            sources=sources,
            total_pages=len(pages),
            total_sources=len(sources),
        )

        # Write file
        self.index_path.write_text(content)

    def obsidian_link(self, name: str) -> str:
        """Create Obsidian link."""
        return f"[[{name}]]"

    def _generate_content(
        self,
        entity_groups: dict[str, list[Any]],
        topics: list[Any],
        comparisons: list[Any],
        sources: list[Any],
        total_pages: int,
        total_sources: int,
    ) -> str:
        """Generate index.md content."""
        parts = []

        # Header
        now = datetime.now().strftime("%Y-%m-%d")
        parts.append(f"# Wiki Index\n\n")
        parts.append(f"> Last updated: {now} · {total_pages} pages · {total_sources} sources\n")

        # Entities section
        parts.append("\n## Entities\n")

        # People
        parts.append("\n### People\n")
        if entity_groups["people"]:
            for page in sorted(entity_groups["people"], key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No people entities yet.*\n")

        # Concepts
        parts.append("\n### Concepts\n")
        if entity_groups["concepts"]:
            for page in sorted(entity_groups["concepts"], key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No concept entities yet.*\n")

        # Organizations
        parts.append("\n### Organizations\n")
        if entity_groups["organizations"]:
            for page in sorted(entity_groups["organizations"], key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No organization entities yet.*\n")

        # Places
        parts.append("\n### Places\n")
        if entity_groups["places"]:
            for page in sorted(entity_groups["places"], key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No place entities yet.*\n")

        # Topics section
        parts.append("\n## Topics\n")
        if topics:
            for page in sorted(topics, key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No topics yet.*\n")

        # Comparisons section
        parts.append("\n## Comparisons\n")
        if comparisons:
            for page in sorted(comparisons, key=lambda p: p.name):
                link = self.obsidian_link(page.name)
                parts.append(f"- {link}\n")
        else:
            parts.append("*No comparisons yet.*\n")

        # Sources section
        parts.append("\n## Sources\n")
        if sources:
            for source in sorted(sources, key=lambda s: s.id):
                link = self._source_link(source)
                parts.append(f"- {link} - {source.title}\n")
        else:
            parts.append("*No sources yet.*\n")

        # Footer
        parts.append("\n---\n*Auto-generated. Updated on every ingest.*\n")

        return "".join(parts)

    def _source_link(self, source: Any) -> str:
        """Create Obsidian link to source file."""
        source_path = source.path
        if source_path.startswith("raw/"):
            return f"[[../{source_path}]]"
        return f"[[{source_path}]]"

    def read(self) -> str:
        """Read current index.md content."""
        if self.index_path.exists():
            return self.index_path.read_text()
        return ""

    def get_stats(self) -> dict[str, int]:
        """Get statistics from current wiki state."""
        pages = self.page_registry.load()
        sources = self.source_registry.load()

        stats = {
            "pages": len(pages),
            "sources": len(sources),
            "entities": len([p for p in pages if p.page_type == "entity"]),
            "topics": len([p for p in pages if p.page_type == "topic"]),
            "comparisons": len([p for p in pages if p.page_type == "comparison"]),
            "people": len([p for p in pages if p.entity_type == "person"]),
            "concepts": len([p for p in pages if p.entity_type == "concept"]),
            "organizations": len([p for p in pages if p.entity_type == "org"]),
            "places": len([p for p in pages if p.entity_type == "place"]),
        }

        return stats