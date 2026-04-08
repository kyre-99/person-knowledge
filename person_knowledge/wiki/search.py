"""Search engine for wiki pages using BM25 and optional vector search.

Supports:
- BM25 keyword search for fast full-text search
- Optional semantic search with sentence-transformers
- Filtering by page type
- Relevance scoring
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from ..wiki import PageManager


@dataclass
class SearchResult:
    """Represents a search result."""
    page_name: str
    page_type: str
    title: str
    score: float
    snippet: str
    path: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "page_name": self.page_name,
            "page_type": self.page_type,
            "title": self.title,
            "score": self.score,
            "snippet": self.snippet,
            "path": self.path,
        }


class SearchEngine:
    """BM25-based search engine for wiki pages."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.page_manager = PageManager(wiki_path, auto_update_index=False, auto_log=False)
        self._bm25 = None
        self._pages_content: list[dict[str, Any]] = []
        self._use_bm25 = False

        # Try to load BM25
        self._init_bm25()

    def _init_bm25(self) -> None:
        """Initialize BM25 indexer."""
        try:
            from rank_bm25 import BM25Okapi
            self._bm25_class = BM25Okapi
            self._use_bm25 = True
        except ImportError:
            self._use_bm25 = False
            self._bm25_class = None

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize text for search."""
        # Simple tokenization: lowercase and split on non-alphanumeric
        text = text.lower()
        tokens = re.findall(r'\b\w+\b', text)
        return tokens

    def _index_pages(self) -> None:
        """Index all wiki pages for search."""
        if self._pages_content:
            return  # Already indexed

        pages = self.page_manager.list_pages()

        for page in pages:
            content = self.page_manager.read_page(page.name)
            if content:
                # Extract title from content
                title = self._extract_title(content) or page.name

                self._pages_content.append({
                    "page_name": page.name,
                    "page_type": page.page_type,
                    "entity_type": page.entity_type,
                    "title": title,
                    "content": content,
                    "path": page.path,
                })

        # Build BM25 index if available
        if self._use_bm25 and self._pages_content:
            corpus = [self._tokenize(p["content"]) for p in self._pages_content]
            self._bm25 = self._bm25_class(corpus)

    def _extract_title(self, content: str) -> Optional[str]:
        """Extract title from markdown content."""
        for line in content.split("\n"):
            if line.startswith("# "):
                return line[2:].strip()
        return None

    def _extract_snippet(self, content: str, query: str, max_length: int = 200) -> str:
        """Extract relevant snippet from content."""
        query_lower = query.lower()
        content_lower = content.lower()

        # Find first occurrence of query
        idx = content_lower.find(query_lower)

        if idx != -1:
            # Get surrounding context
            start = max(0, idx - 50)
            end = min(len(content), idx + len(query) + 100)
            snippet = content[start:end]

            # Clean up
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet = snippet + "..."

            return snippet[:max_length]

        # Fall back to first paragraph
        lines = content.split("\n")
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and len(line) > 20:
                return line[:max_length] + ("..." if len(line) > max_length else "")

        return ""

    def search(
        self,
        query: str,
        page_type: Optional[str] = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        """Search wiki pages.

        Args:
            query: Search query
            page_type: Filter by page type (entity, topic, comparison)
            limit: Maximum results to return

        Returns:
            List of SearchResult objects
        """
        self._index_pages()

        if not self._pages_content:
            return []

        # Filter by page type
        pages_to_search = self._pages_content
        if page_type:
            pages_to_search = [p for p in self._pages_content if p["page_type"] == page_type]

        if not pages_to_search:
            return []

        results = []

        if self._use_bm25 and self._bm25:
            # Use BM25 for scoring
            query_tokens = self._tokenize(query)
            all_scores = self._bm25.get_scores(query_tokens)

            # Get indices of filtered pages in full list
            page_indices = [i for i, p in enumerate(self._pages_content) if p in pages_to_search]

            # Get scores for filtered pages
            scored_pages = []
            for idx in page_indices:
                score = all_scores[idx]
                if score > 0:
                    scored_pages.append((self._pages_content[idx], score))

            # Sort by score
            scored_pages.sort(key=lambda x: x[1], reverse=True)

            for page, score in scored_pages[:limit]:
                snippet = self._extract_snippet(page["content"], query)
                results.append(SearchResult(
                    page_name=page["page_name"],
                    page_type=page["page_type"],
                    title=page["title"],
                    score=round(score, 4),
                    snippet=snippet,
                    path=page["path"],
                ))
        else:
            # Fall back to simple substring search
            query_lower = query.lower()

            for page in pages_to_search:
                if query_lower in page["content"].lower():
                    snippet = self._extract_snippet(page["content"], query)
                    results.append(SearchResult(
                        page_name=page["page_name"],
                        page_type=page["page_type"],
                        title=page["title"],
                        score=1.0,
                        snippet=snippet,
                        path=page["path"],
                    ))

                if len(results) >= limit:
                    break

        return results

    def search_entities(
        self,
        query: str,
        entity_type: Optional[str] = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        """Search entity pages.

        Args:
            query: Search query
            entity_type: Filter by entity type (person, concept, org, place)
            limit: Maximum results

        Returns:
            List of SearchResult objects
        """
        results = self.search(query, page_type="entity", limit=limit)

        if entity_type:
            # Filter by entity type
            results = [r for r in results
                       if self.page_manager.get_page(r.page_name)
                       and self.page_manager.get_page(r.page_name).entity_type == entity_type]

        return results


class SemanticSearchEngine:
    """Optional semantic search using sentence-transformers."""

    def __init__(self, wiki_path: Path):
        self.wiki_path = wiki_path
        self.page_manager = PageManager(wiki_path, auto_update_index=False, auto_log=False)
        self._embedder = None
        self._embeddings = None
        self._pages_content: list[dict[str, Any]] = []

        # Try to load sentence-transformers
        self._init_embedder()

    def _init_embedder(self) -> None:
        """Initialize sentence embedder."""
        try:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer('all-MiniLM-L6-v2')
        except ImportError:
            self._embedder = None

    def _index_pages(self) -> None:
        """Index pages for semantic search."""
        if not self._embedder:
            return

        if self._embeddings is not None:
            return

        pages = self.page_manager.list_pages()
        texts = []

        for page in pages:
            content = self.page_manager.read_page(page.name)
            if content:
                # Use first 1000 chars for embedding
                text = content[:1000]
                texts.append(text)

                self._pages_content.append({
                    "page_name": page.name,
                    "page_type": page.page_type,
                    "title": self._extract_title(content) or page.name,
                    "path": page.path,
                })

        if texts:
            self._embeddings = self._embedder.encode(texts)

    def _extract_title(self, content: str) -> Optional[str]:
        """Extract title from content."""
        for line in content.split("\n"):
            if line.startswith("# "):
                return line[2:].strip()
        return None

    def search(
        self,
        query: str,
        page_type: Optional[str] = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        """Semantic search for wiki pages."""
        if not self._embedder:
            raise ImportError("sentence-transformers not installed. Install with: uv sync --extra search")

        self._index_pages()

        if not self._embeddings is not None or not self._pages_content:
            return []

        import numpy as np

        # Encode query
        query_embedding = self._embedder.encode([query])[0]

        # Compute similarities
        similarities = np.dot(self._embeddings, query_embedding)

        # Get top results
        top_indices = np.argsort(similarities)[::-1][:limit * 2]  # Get extra for filtering

        results = []
        for idx in top_indices:
            page = self._pages_content[idx]

            if page_type and page["page_type"] != page_type:
                continue

            results.append(SearchResult(
                page_name=page["page_name"],
                page_type=page["page_type"],
                title=page["title"],
                score=float(similarities[idx]),
                snippet="",  # Would need full content for snippet
                path=page["path"],
            ))

            if len(results) >= limit:
                break

        return results

    def is_available(self) -> bool:
        """Check if semantic search is available."""
        return self._embedder is not None