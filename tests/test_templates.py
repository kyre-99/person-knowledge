"""Tests for Jinja2 template rendering."""

from pathlib import Path

import pytest

from person_knowledge.wiki.templates import TemplateRenderer


class TestTemplateRenderer:
    """Tests for TemplateRenderer."""

    def test_init(self, temp_dir: Path) -> None:
        """Test renderer initialization."""
        renderer = TemplateRenderer(temp_dir)

        assert renderer.wiki_path == temp_dir
        assert renderer.user_templates_dir == temp_dir / ".wiki" / "templates"

    def test_render_entity_page(self, temp_dir: Path) -> None:
        """Test rendering an entity page."""
        renderer = TemplateRenderer(temp_dir)

        content = renderer.render_entity(
            title="John Doe",
            entity_type="person",
            sources=[{"id": "src_001", "link": "[[../raw/articles/test]]", "title": "Test Article"}],
        )

        assert "# John Doe" in content
        assert "> Person · 1 source(s)" in content
        assert "## Summary" in content
        assert "## Key Points" in content
        assert "## Sources" in content
        assert "[[../raw/articles/test]]" in content

    def test_render_topic_page(self, temp_dir: Path) -> None:
        """Test rendering a topic page."""
        renderer = TemplateRenderer(temp_dir)

        content = renderer.render_topic(
            title="Machine Learning",
            sources=[],
        )

        assert "# Machine Learning" in content
        assert "> Topic · 0 source(s)" in content
        assert "## Summary" in content

    def test_render_comparison_page(self, temp_dir: Path) -> None:
        """Test rendering a comparison page."""
        renderer = TemplateRenderer(temp_dir)

        content = renderer.render_comparison(
            title="Python vs JavaScript",
            entity_a="Python",
            entity_b="JavaScript",
        )

        assert "# Python vs JavaScript" in content
        assert "> Comparison" in content
        assert "Python" in content
        assert "JavaScript" in content

    def test_render_with_sources(self, temp_dir: Path) -> None:
        """Test rendering with multiple sources."""
        renderer = TemplateRenderer(temp_dir)

        sources = [
            {"id": "src_001", "link": "[[source1]]", "title": "Source 1"},
            {"id": "src_002", "link": "[[source2]]", "title": "Source 2"},
        ]

        content = renderer.render_entity(
            title="Test Entity",
            entity_type="concept",
            sources=sources,
        )

        assert "[[source1]]" in content
        assert "[[source2]]" in content
        assert "Source 1" in content
        assert "Source 2" in content

    def test_render_with_extra_content(self, temp_dir: Path) -> None:
        """Test rendering with extra content."""
        renderer = TemplateRenderer(temp_dir)

        extra = "## Notes\n\nSome additional notes."

        content = renderer.render_topic(
            title="Test Topic",
            extra_content=extra,
        )

        assert "## Notes" in content
        assert "Some additional notes" in content

    def test_render_with_related(self, temp_dir: Path) -> None:
        """Test rendering with related pages."""
        renderer = TemplateRenderer(temp_dir)

        content = renderer.render(
            page_type="entity",
            title="Test",
            entity_type="person",
            related=["person--john", "concept--ai"],
        )

        assert "## Related" in content

    def test_render_entity_types(self, temp_dir: Path) -> None:
        """Test rendering all entity types."""
        renderer = TemplateRenderer(temp_dir)

        for entity_type in ["person", "concept", "org", "place"]:
            content = renderer.render_entity(
                title=f"Test {entity_type}",
                entity_type=entity_type,
            )

            assert entity_type.capitalize() in content

    def test_get_template_content(self, temp_dir: Path) -> None:
        """Test getting raw template content."""
        renderer = TemplateRenderer(temp_dir)

        content = renderer.get_template_content("entity")

        assert "{{ title }}" in content
        assert "entity_type" in content  # Variable is used in template

    def test_list_templates(self, temp_dir: Path) -> None:
        """Test listing available templates."""
        renderer = TemplateRenderer(temp_dir)

        templates = renderer.list_templates()

        assert "entity" in templates
        assert "topic" in templates
        assert "comparison" in templates

    def test_is_user_template_false(self, temp_dir: Path) -> None:
        """Test checking for user template when none exists."""
        renderer = TemplateRenderer(temp_dir)

        assert not renderer.is_user_template("entity")
        assert not renderer.is_user_template("topic")

    def test_user_template_override(self, temp_dir: Path) -> None:
        """Test that user templates override built-in templates."""
        # Create user template directory and custom template
        user_templates = temp_dir / ".wiki" / "templates"
        user_templates.mkdir(parents=True, exist_ok=True)

        custom_template = "# Custom Entity: {{ title }}\n\nThis is a custom template."
        (user_templates / "entity.md.j2").write_text(custom_template)

        renderer = TemplateRenderer(temp_dir)

        # Check that user template is detected
        assert renderer.is_user_template("entity")

        # Render and verify custom template is used
        content = renderer.render_entity(
            title="Test",
            entity_type="person",
        )

        assert "Custom Entity: Test" in content
        assert "custom template" in content

    def test_render_invalid_page_type(self, temp_dir: Path) -> None:
        """Test rendering with invalid page type."""
        renderer = TemplateRenderer(temp_dir)

        with pytest.raises(ValueError, match="Unknown page type"):
            renderer.render(page_type="invalid", title="Test")

    def test_template_not_found(self, temp_dir: Path) -> None:
        """Test error when template file is missing."""
        renderer = TemplateRenderer(temp_dir)

        # Mock missing template by modifying the map
        original_map = renderer.TEMPLATE_MAP.copy()
        renderer.TEMPLATE_MAP["missing"] = "nonexistent.md.j2"

        try:
            with pytest.raises(FileNotFoundError):
                renderer.render(page_type="missing", title="Test")
        finally:
            renderer.TEMPLATE_MAP = original_map


class TestTemplateRendererIntegration:
    """Integration tests for template rendering with PageManager."""

    def test_page_manager_uses_templates(self, initialized_wiki: Path) -> None:
        """Test that PageManager uses template renderer."""
        from person_knowledge.wiki import PageManager

        manager = PageManager(initialized_wiki)

        # Create a page
        page = manager.create_page(
            page_type="entity",
            title="Test Person",
            entity_type="person",
        )

        # Read content
        content = initialized_wiki / page.path
        content_text = content.read_text()

        # Should have template-rendered content
        assert "# Test Person" in content_text
        assert "Person" in content_text or "person" in content_text.lower()

    def test_page_manager_fallback_without_jinja2(self, temp_dir: Path) -> None:
        """Test that PageManager falls back when Jinja2 unavailable."""
        from person_knowledge.wiki import PageManager
        from person_knowledge.core import WikiStorage

        # Initialize wiki
        storage = WikiStorage(temp_dir)
        storage.initialize()

        # Create manager with templates disabled
        manager = PageManager(temp_dir, use_templates=False)

        page = manager.create_page(
            page_type="topic",
            title="Test Topic",
        )

        # Should still work with legacy method
        assert page.name == "topic--test-topic"
        content = (temp_dir / page.path).read_text()
        assert "# Test Topic" in content