"""Tests for WikiConfig module."""

from person_knowledge.core import WikiConfig


class TestWikiConfig:
    """Tests for wiki configuration."""

    def test_load_returns_default_config(self, wiki_dir) -> None:
        """Test load returns default config when no config exists."""
        config = WikiConfig(wiki_dir)
        loaded = config.load()

        assert loaded["wiki_name"] == "Personal Knowledge Wiki"
        assert loaded["auto_update_index"] is True

    def test_save_creates_config_file(self, wiki_dir) -> None:
        """Test save creates config.json file."""
        config = WikiConfig(wiki_dir)
        config.load()
        config.save()

        config_path = wiki_dir / ".wiki" / "config.json"
        assert config_path.exists()

    def test_get_returns_value(self, wiki_dir) -> None:
        """Test get returns configuration value."""
        config = WikiConfig(wiki_dir)
        config.load()

        assert config.get("wiki_name") == "Personal Knowledge Wiki"
        assert config.get("nonexistent", "default") == "default"

    def test_set_updates_value(self, wiki_dir) -> None:
        """Test set updates configuration value."""
        config = WikiConfig(wiki_dir)
        config.load()
        config.set("wiki_name", "My Knowledge Base")

        assert config.get("wiki_name") == "My Knowledge Base"

        # Verify saved to file
        import json
        config_path = wiki_dir / ".wiki" / "config.json"
        saved_config = json.loads(config_path.read_text())
        assert saved_config["wiki_name"] == "My Knowledge Base"