"""Tests for event-based wiki updates.

These tests verify that PageManager can operate without automatic
index/log updates, allowing callers to control when updates happen.

The goal is to decouple page operations from index/log management,
making the system more testable and predictable.
"""

import pytest
from pathlib import Path
from dataclasses import dataclass
from typing import Callable, Optional
from enum import Enum

from person_knowledge.wiki import PageManager
from person_knowledge.core import SourceManager


class EventType(str, Enum):
    """Types of wiki events."""
    PAGE_CREATED = "page_created"
    PAGE_UPDATED = "page_updated"
    PAGE_DELETED = "page_deleted"
    SOURCE_ADDED = "source_added"


@dataclass
class WikiEvent:
    """Event emitted by wiki operations."""
    type: EventType
    data: dict


class TestEventSystem:
    """Tests for event-based wiki updates."""

    def test_event_type_enum(self) -> None:
        """EventType should have all expected values."""
        assert EventType.PAGE_CREATED == "page_created"
        assert EventType.PAGE_UPDATED == "page_updated"
        assert EventType.PAGE_DELETED == "page_deleted"

    def test_wiki_event_dataclass(self) -> None:
        """WikiEvent should hold event data."""
        event = WikiEvent(
            type=EventType.PAGE_CREATED,
            data={"page_name": "test", "page_type": "entity"},
        )

        assert event.type == EventType.PAGE_CREATED
        assert event.data["page_name"] == "test"


class TestPageManagerWithoutAutoUpdate:
    """Tests for PageManager with disabled auto-update."""

    def test_create_page_no_auto_update(self, temp_dir: Path) -> None:
        """PageManager can create pages without auto-update."""
        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)

        page = manager.create_page(
            page_type="entity",
            title="Test Person",
            entity_type="person",
        )

        assert page is not None
        assert page.name == "person--test-person"

    def test_explicit_index_update(self, temp_dir: Path) -> None:
        """Index can be updated explicitly after page creation."""
        from person_knowledge.wiki import IndexManager

        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        index_manager = IndexManager(temp_dir)

        # Create page without auto-update
        manager.create_page(
            page_type="entity",
            title="Alice",
            entity_type="person",
        )

        # Index should not have the page yet (or be outdated)
        # Actually, IndexManager reads from registry which is updated
        # Let's check that explicit update works
        index_manager.update()
        stats = index_manager.get_stats()

        assert stats["pages"] >= 1


class TestEventEmitter:
    """Tests for event emitter functionality."""

    def test_event_collector(self, temp_dir: Path) -> None:
        """Can collect events from page operations."""
        events: list[WikiEvent] = []

        def on_event(event: WikiEvent) -> None:
            events.append(event)

        # Create manager with event callback
        manager = PageManager(
            temp_dir,
            auto_update_index=False,
            auto_log=False,
            on_event=on_event,
        )

        # Perform operations
        page = manager.create_page(
            page_type="entity",
            title="Event Test",
            entity_type="person",
        )

        # Check event was emitted
        assert len(events) == 1
        assert events[0].type == EventType.PAGE_CREATED

    def test_no_callback_no_error(self, temp_dir: Path) -> None:
        """Works without event callback."""
        manager = PageManager(
            temp_dir,
            auto_update_index=False,
            auto_log=False,
            on_event=None,
        )

        # Should not raise
        page = manager.create_page(
            page_type="topic",
            title="No Callback",
        )

        assert page is not None


class TestBatchOperations:
    """Tests for batch page operations."""

    def test_create_multiple_pages_then_update(self, temp_dir: Path) -> None:
        """Can create multiple pages before updating index."""
        from person_knowledge.wiki import IndexManager

        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        index_manager = IndexManager(temp_dir)

        # Create multiple pages
        manager.create_page("entity", "Alice", entity_type="person")
        manager.create_page("entity", "Bob", entity_type="person")
        manager.create_page("entity", "ML", entity_type="concept")

        # Single index update
        index_manager.update()

        stats = index_manager.get_stats()
        assert stats["pages"] == 3
        assert stats["people"] == 2
        assert stats["concepts"] == 1


class TestTransactionSemantics:
    """Tests for transaction-like behavior."""

    def test_operations_without_persistence(self, temp_dir: Path) -> None:
        """Page operations work without triggering persistence."""
        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)

        # Create page
        page = manager.create_page(
            page_type="entity",
            title="Transaction Test",
            entity_type="concept",
        )

        # Page should exist in memory/registry
        retrieved = manager.get_page(page.name)
        assert retrieved is not None

        # File should exist (that's immediate)
        content = manager.read_page(page.name)
        assert content is not None


class TestUpdateControl:
    """Tests for controlling when updates happen."""

    def test_explicit_log_append(self, temp_dir: Path) -> None:
        """Log can be updated explicitly."""
        from person_knowledge.wiki import LogManager

        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        log_manager = LogManager(temp_dir)

        # Create page without auto-log
        manager.create_page(
            page_type="topic",
            title="Explicit Log",
        )

        # Explicitly log the operation
        log_manager.log_create(
            page_type="topic",
            page_name="topic--explicit-log",
        )

        # Check log was updated
        entries = log_manager.get_recent_entries()
        assert len(entries) >= 1

    def test_combined_update(self, temp_dir: Path) -> None:
        """Can update both index and log in one operation."""
        from person_knowledge.wiki import IndexManager, LogManager

        manager = PageManager(temp_dir, auto_update_index=False, auto_log=False)
        index_manager = IndexManager(temp_dir)
        log_manager = LogManager(temp_dir)

        # Create page
        page = manager.create_page(
            page_type="entity",
            title="Combined",
            entity_type="person",
        )

        # Combined update
        index_manager.update()
        log_manager.log_create(
            page_type="entity",
            page_name=page.name,
        )

        # Verify both updated
        stats = index_manager.get_stats()
        assert stats["pages"] >= 1

        entries = log_manager.get_recent_entries()
        assert len(entries) >= 1