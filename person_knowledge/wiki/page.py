"""Wiki page management: creation, updates, and templates."""

import json
import yaml
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, asdict

from person_knowledge.core.sources import Source, SourceRegistry
from person_knowledge.utils import (
    slugify,
    format_timestamp,
    format_frontmatter,
    parse_frontmatter as parse_yaml_frontmatter,
    obsidian_link,
)


class EventType:
    """Types of wiki events."""
    PAGE_CREATED = "page_created"
    PAGE_UPDATED = "page_updated"
    PAGE_DELETED = "page_deleted"


class WikiEvent:
    """Event emitted by wiki operations."""

    def __init__(self, event_type: str, data: dict):
        self.type = event_type
        self.data = data


@dataclass
class WikiPage:
    """Represents a wiki page (entity or topic)."""
    name: str
    page_type: str  # entity, topic, comparison
    path: str  # relative path within wiki
    created: str
    updated: str
    sources: list[str]  # source IDs
    entity_type: Optional[str] = None  # person, concept, org, place (for entities)
    related: Optional[list[str]] = None  # related page names

    def __post_init__(self):
        if self.related is None:
            self.related = []

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PageRegistry:
    """Manages pages.json registry for tracking wiki pages."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.registry_path = wiki_path / ".wiki" / "pages.json"
        self._pages: list[WikiPage] = []

    def load(self) -> list[WikiPage]:
        """Load pages from registry."""
        if self.registry_path.exists():
            data = json.loads(self.registry_path.read_text())
            self._pages = [WikiPage(**p) for p in data.get("pages", [])]
        return self._pages

    def save(self) -> None:
        """Save pages to registry."""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"pages": [p.to_dict() for p in self._pages]}
        self.registry_path.write_text(json.dumps(data, indent=2))

    def add(self, page: WikiPage) -> WikiPage:
        """Add a new page to registry."""
        if not self._pages:
            self.load()
        self._pages.append(page)
        self.save()
        return page

    def get(self, name: str) -> Optional[WikiPage]:
        """Get a page by name."""
        if not self._pages:
            self.load()
        for page in self._pages:
            if page.name == name:
                return page
        return None

    def update(self, page: WikiPage) -> None:
        """Update an existing page."""
        if not self._pages:
            self.load()
        for i, p in enumerate(self._pages):
            if p.name == page.name:
                self._pages[i] = page
                break
        self.save()

    def list(self, page_type: Optional[str] = None) -> list[WikiPage]:
        """List pages, optionally filtered by type."""
        if not self._pages:
            self.load()
        if page_type:
            return [p for p in self._pages if p.page_type == page_type]
        return self._pages

    def delete(self, name: str) -> bool:
        """Delete a page from registry."""
        if not self._pages:
            self.load()
        for i, p in enumerate(self._pages):
            if p.name == name:
                self._pages.pop(i)
                self.save()
                return True
        return False


class PageManager:
    """Manages wiki page creation and updates."""

    ENTITY_TYPES = ["person", "concept", "org", "place"]
    PAGE_TYPES = ["entity", "topic", "comparison"]

    TYPE_DIRS = {
        "entity": "entities",
        "topic": "topics",
        "comparison": "comparisons",
    }

    def __init__(
        self,
        wiki_path: Path,
        auto_update_index: bool = True,
        auto_log: bool = True,
        on_event: Optional[callable] = None,
        use_templates: bool = True,
    ):
        self.wiki_path = wiki_path
        self.wiki_content_path = wiki_path / "wiki"
        self.registry = PageRegistry(wiki_path)
        self.source_registry = SourceRegistry(wiki_path)
        self.auto_update_index = auto_update_index
        self.auto_log = auto_log
        self.on_event = on_event
        self.use_templates = use_templates
        # Lazy load managers
        self._index_manager = None
        self._log_manager = None
        self._template_renderer = None

    @property
    def index_manager(self):
        """Lazy load IndexManager."""
        if self._index_manager is None:
            from .index import IndexManager
            self._index_manager = IndexManager(self.wiki_path)
        return self._index_manager

    @property
    def log_manager(self):
        """Lazy load LogManager."""
        if self._log_manager is None:
            from .log import LogManager
            self._log_manager = LogManager(self.wiki_path)
        return self._log_manager

    @property
    def template_renderer(self):
        """Lazy load TemplateRenderer."""
        if self._template_renderer is None:
            from .templates import TemplateRenderer
            try:
                self._template_renderer = TemplateRenderer(self.wiki_path)
            except ImportError:
                self._template_renderer = None  # Fall back to legacy method
        return self._template_renderer

    def page_name(self, page_type: str, title: str, entity_type: Optional[str] = None) -> str:
        """Generate page name with prefix."""
        page_slug = slugify(title)
        if page_type == "entity" and entity_type:
            return f"{entity_type}--{page_slug}"
        elif page_type == "topic":
            return f"topic--{page_slug}"
        elif page_type == "comparison":
            return f"comparison--{page_slug}"
        return page_slug

    def create_page(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str] = None,
        sources: Optional[list[str]] = None,
        content: Optional[str] = None,
    ) -> WikiPage:
        """Create a new wiki page."""
        if page_type not in self.PAGE_TYPES:
            raise ValueError(f"Invalid page type: {page_type}")

        if page_type == "entity" and entity_type not in self.ENTITY_TYPES:
            raise ValueError(f"Invalid entity type: {entity_type}")

        # Generate page name
        name = self.page_name(page_type, title, entity_type)

        # Check if page already exists
        existing = self.registry.get(name)
        if existing:
            return self.update_page(name, sources=sources)

        # Determine directory
        dir_name = self.TYPE_DIRS.get(page_type, "entities")
        page_dir = self.wiki_content_path / dir_name
        page_dir.mkdir(parents=True, exist_ok=True)

        # Generate file path
        file_path = page_dir / f"{name}.md"

        # Create frontmatter
        now = datetime.now().strftime("%Y-%m-%d")
        frontmatter: dict[str, Any] = {
            "type": page_type,
            "created": now,
            "updated": now,
            "sources": sources or [],
        }
        if entity_type:
            frontmatter["entity_type"] = entity_type

        # Generate content
        page_content = self._generate_content(
            page_type=page_type,
            title=title,
            entity_type=entity_type,
            sources=sources or [],
            extra_content=content,
        )

        # Combine frontmatter and content
        full_content = "---\n" + yaml.dump(frontmatter) + "---\n\n" + page_content

        # Write file
        file_path.write_text(full_content)

        # Create page record
        page = WikiPage(
            name=name,
            page_type=page_type,
            entity_type=entity_type,
            path=str(file_path.relative_to(self.wiki_path)),
            created=now,
            updated=now,
            sources=sources or [],
        )

        # Add to registry
        self.registry.add(page)

        # Emit event
        if self.on_event:
            self.on_event(WikiEvent(
                EventType.PAGE_CREATED,
                {"page_name": page.name, "page_type": page_type, "entity_type": entity_type},
            ))

        # Auto-update index and log
        if self.auto_update_index:
            self.index_manager.update()
        if self.auto_log:
            self.log_manager.log_create(
                page_type=page_type,
                page_name=page.name,
                sources=sources,
            )

        return page

    def update_page(
        self,
        name: str,
        sources: Optional[list[str]] = None,
        related: Optional[list[str]] = None,
        content: Optional[str] = None,
    ) -> WikiPage:
        """Update an existing wiki page."""
        page = self.registry.get(name)
        if not page:
            raise ValueError(f"Page not found: {name}")

        file_path = self.wiki_path / page.path
        if not file_path.exists():
            raise ValueError(f"Page file not found: {page.path}")

        # Read existing content
        existing_content = file_path.read_text()
        frontmatter, body = self._parse_frontmatter(existing_content)

        # Update frontmatter
        now = datetime.now().strftime("%Y-%m-%d")
        frontmatter["updated"] = now

        if sources:
            # Merge sources (avoid duplicates)
            existing_sources = frontmatter.get("sources", [])
            merged_sources = list(set(existing_sources + sources))
            frontmatter["sources"] = merged_sources
            page.sources = merged_sources

        if related:
            # Merge related pages
            existing_related = frontmatter.get("related", [])
            merged_related = list(set(existing_related + related))
            frontmatter["related"] = merged_related
            page.related = merged_related

        # Update timestamp in page record
        page.updated = now

        # Reconstruct content
        new_body = body
        if content:
            # Append new content
            new_body = body.rstrip() + "\n\n" + content

        full_content = "---\n" + yaml.dump(frontmatter) + "---\n\n" + new_body

        # Write updated file
        file_path.write_text(full_content)

        # Update registry
        self.registry.update(page)

        # Emit event
        if self.on_event:
            self.on_event(WikiEvent(
                EventType.PAGE_UPDATED,
                {"page_name": page.name, "sources_added": sources, "related_added": related},
            ))

        # Auto-update index and log
        if self.auto_update_index:
            self.index_manager.update()
        if self.auto_log:
            self.log_manager.log_update(
                page_name=page.name,
                sources_added=sources,
                related_added=related,
            )

        return page

    def _parse_frontmatter(self, content: str) -> tuple[dict[str, Any], str]:
        """Parse YAML frontmatter and return (frontmatter, body)."""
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

    def _generate_content(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str],
        sources: list[str],
        extra_content: Optional[str] = None,
    ) -> str:
        """Generate markdown content for a page.

        Uses Jinja2 templates if available, falls back to legacy method.
        """
        # Try to use template renderer
        if self.use_templates and self.template_renderer:
            return self._generate_content_with_template(
                page_type=page_type,
                title=title,
                entity_type=entity_type,
                sources=sources,
                extra_content=extra_content,
            )

        # Fall back to legacy method
        return self._generate_content_legacy(
            page_type=page_type,
            title=title,
            entity_type=entity_type,
            sources=sources,
            extra_content=extra_content,
        )

    def _generate_content_with_template(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str],
        sources: list[str],
        extra_content: Optional[str] = None,
    ) -> str:
        """Generate content using Jinja2 templates."""
        # Prepare source data for template
        source_data = []
        for source_id in sources:
            source = self.source_registry.get(source_id)
            if source:
                source_data.append({
                    "id": source_id,
                    "link": self._source_link(source),
                    "title": source.title,
                })
            else:
                source_data.append({
                    "id": source_id,
                    "link": source_id,
                    "title": f"{source_id} (source not found)",
                })

        # Render template
        return self.template_renderer.render(
            page_type=page_type,
            title=title,
            entity_type=entity_type,
            sources=source_data,
            extra_content=extra_content,
        )

    def _generate_content_legacy(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str],
        sources: list[str],
        extra_content: Optional[str] = None,
    ) -> str:
        """Generate markdown content using legacy hardcoded method."""
        parts = []

        # Title
        parts.append(f"# {title}\n")

        # Metadata line
        if page_type == "entity" and entity_type:
            type_label = entity_type.capitalize()
            source_count = len(sources)
            parts.append(f"\n> {type_label} · {source_count} source(s)\n")

        elif page_type == "topic":
            source_count = len(sources)
            parts.append(f"\n> Topic · {source_count} source(s)\n")

        # Summary placeholder
        parts.append("\n## Summary\n\n[Summary placeholder]\n")

        # Key Points placeholder
        parts.append("\n## Key Points\n\n- [Key point placeholder]\n")

        # Sources section
        if sources:
            parts.append("\n## Sources\n\n")
            for source_id in sources:
                source = self.source_registry.get(source_id)
                if source:
                    # Create Obsidian link to source file
                    link = self._source_link(source)
                    parts.append(f"- {link} - {source.title}\n")
                else:
                    parts.append(f"- {source_id} (source not found)\n")

        # Related placeholder
        parts.append("\n## Related\n\n- [[related-placeholder]]\n")

        # Extra content
        if extra_content:
            parts.append(f"\n{extra_content}\n")

        # Footer with index link
        parts.append("\n---\n*See [[index]] for navigation*\n")

        return "".join(parts)

    def _source_link(self, source: Source) -> str:
        """Create Obsidian link to source file."""
        # Use relative path from wiki/ to raw/
        # e.g., [[../raw/articles/article-name]]
        source_path = source.path
        if source_path.startswith("raw/"):
            # Create link relative to wiki directory
            return f"[[../{source_path}]]"
        return f"[[{source_path}]]"

    def obsidian_link(self, page_name: str) -> str:
        """Create Obsidian link to another wiki page."""
        return f"[[{page_name}]]"

    def read_page(self, name: str) -> Optional[str]:
        """Read page content by name."""
        page = self.registry.get(name)
        if page:
            file_path = self.wiki_path / page.path
            if file_path.exists():
                return file_path.read_text()
        return None

    def get_page(self, name: str) -> Optional[WikiPage]:
        """Get page metadata by name."""
        return self.registry.get(name)

    def list_pages(self, page_type: Optional[str] = None) -> list[WikiPage]:
        """List all pages, optionally filtered by type."""
        return self.registry.list(page_type)

    def delete_page(self, name: str) -> bool:
        """Delete a page and its file."""
        page = self.registry.get(name)
        if not page:
            return False

        file_path = self.wiki_path / page.path
        if file_path.exists():
            file_path.unlink()

        result = self.registry.delete(name)

        # Emit event and auto-update
        if result:
            if self.on_event:
                self.on_event(WikiEvent(
                    EventType.PAGE_DELETED,
                    {"page_name": page.name, "page_type": page.page_type},
                ))
            if self.auto_update_index:
                self.index_manager.update()
            if self.auto_log:
                self.log_manager.log_delete(
                    page_type=page.page_type,
                    page_name=page.name,
                )

        return result