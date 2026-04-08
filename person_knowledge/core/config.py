"""Wiki configuration management."""

import json
from pathlib import Path
from typing import Any


class WikiConfig:
    """Manages wiki configuration in .wiki/config.json."""

    DEFAULT_CONFIG = {
        "wiki_name": "Personal Knowledge Wiki",
        "default_source_type": "article",
        "auto_update_index": True,
        "auto_append_log": True,
    }

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.config_path = wiki_path / ".wiki" / "config.json"
        self._config: dict[str, Any] = {}

    def load(self) -> dict[str, Any]:
        """Load configuration from file."""
        if self.config_path.exists():
            self._config = json.loads(self.config_path.read_text())
        else:
            self._config = self.DEFAULT_CONFIG.copy()
        return self._config

    def save(self) -> None:
        """Save configuration to file."""
        self.config_path.write_text(json.dumps(self._config, indent=2))

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        if not self._config:
            self.load()
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set configuration value."""
        if not self._config:
            self.load()
        self._config[key] = value
        self.save()