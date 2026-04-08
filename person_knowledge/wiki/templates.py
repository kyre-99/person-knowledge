"""Template rendering for wiki pages using Jinja2.

Supports user-customizable templates by checking .wiki/templates/
before falling back to built-in templates.
"""

from pathlib import Path
from typing import Any, Optional

try:
    from jinja2 import Environment, FileSystemLoader, Template
    HAS_JINJA2 = True
except ImportError:
    HAS_JINJA2 = False
    Environment = None
    FileSystemLoader = None
    Template = None


class TemplateRenderer:
    """Renders wiki pages using Jinja2 templates."""

    TEMPLATE_MAP = {
        "entity": "entity.md.j2",
        "topic": "topic.md.j2",
        "comparison": "comparison.md.j2",
    }

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.user_templates_dir = wiki_path / ".wiki" / "templates"
        # Templates are in person_knowledge/templates/ (parent of wiki/)
        self.builtin_templates_dir = Path(__file__).parent.parent / "templates"

        if not HAS_JINJA2:
            raise ImportError("Jinja2 not installed. Install with: uv add jinja2")

    def _get_environment(self, template_dir: Path) -> Environment:
        """Create Jinja2 environment for a template directory."""
        return Environment(
            loader=FileSystemLoader(str(template_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def _find_template_path(self, page_type: str) -> tuple[Path, str]:
        """Find template file, preferring user templates over built-in.

        Returns:
            tuple of (template_dir, template_filename)
        """
        template_name = self.TEMPLATE_MAP.get(page_type)
        if not template_name:
            raise ValueError(f"Unknown page type: {page_type}")

        # Check user templates first
        user_template = self.user_templates_dir / template_name
        if user_template.exists():
            return self.user_templates_dir, template_name

        # Fall back to built-in templates
        builtin_template = self.builtin_templates_dir / template_name
        if builtin_template.exists():
            return self.builtin_templates_dir, template_name

        raise FileNotFoundError(f"Template not found: {template_name}")

    def render(
        self,
        page_type: str,
        title: str,
        entity_type: Optional[str] = None,
        sources: Optional[list[dict[str, str]]] = None,
        related: Optional[list[str]] = None,
        extra_content: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """Render a wiki page using the appropriate template.

        Args:
            page_type: Type of page (entity, topic, comparison)
            title: Page title
            entity_type: Entity type for entity pages (person, concept, org, place)
            sources: List of source dicts with 'link' and 'title' keys
            related: List of related page names
            extra_content: Additional content to append
            **kwargs: Additional template variables

        Returns:
            Rendered markdown content
        """
        template_dir, template_name = self._find_template_path(page_type)
        env = self._get_environment(template_dir)
        template = env.get_template(template_name)

        # Prepare template context
        context = {
            "title": title,
            "entity_type": entity_type,
            "sources": sources or [],
            "related": related or [],
            "extra_content": extra_content,
            **kwargs,
        }

        return template.render(**context)

    def render_entity(
        self,
        title: str,
        entity_type: str,
        sources: Optional[list[dict[str, str]]] = None,
        related: Optional[list[str]] = None,
        extra_content: Optional[str] = None,
    ) -> str:
        """Render an entity page."""
        return self.render(
            page_type="entity",
            title=title,
            entity_type=entity_type,
            sources=sources,
            related=related,
            extra_content=extra_content,
        )

    def render_topic(
        self,
        title: str,
        sources: Optional[list[dict[str, str]]] = None,
        related: Optional[list[str]] = None,
        extra_content: Optional[str] = None,
    ) -> str:
        """Render a topic page."""
        return self.render(
            page_type="topic",
            title=title,
            sources=sources,
            related=related,
            extra_content=extra_content,
        )

    def render_comparison(
        self,
        title: str,
        entity_a: Optional[str] = None,
        entity_b: Optional[str] = None,
        sources: Optional[list[dict[str, str]]] = None,
        related: Optional[list[str]] = None,
        extra_content: Optional[str] = None,
    ) -> str:
        """Render a comparison page."""
        return self.render(
            page_type="comparison",
            title=title,
            entity_a=entity_a,
            entity_b=entity_b,
            sources=sources,
            related=related,
            extra_content=extra_content,
        )

    def get_template_content(self, page_type: str) -> str:
        """Get raw template content for a page type."""
        template_dir, template_name = self._find_template_path(page_type)
        template_path = template_dir / template_name
        return template_path.read_text()

    def list_templates(self) -> dict[str, Path]:
        """List all available templates with their paths."""
        templates = {}

        for page_type, template_name in self.TEMPLATE_MAP.items():
            try:
                template_dir, _ = self._find_template_path(page_type)
                templates[page_type] = template_dir / template_name
            except FileNotFoundError:
                pass

        return templates

    def is_user_template(self, page_type: str) -> bool:
        """Check if a page type uses a user-defined template."""
        template_name = self.TEMPLATE_MAP.get(page_type)
        if not template_name:
            return False

        user_template = self.user_templates_dir / template_name
        return user_template.exists()