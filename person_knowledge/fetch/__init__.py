"""Fetch modules for web scraping and PDF parsing."""

from .web import WebFetcher, fetch_url
from .pdf import PDFParser, parse_pdf

__all__ = ["WebFetcher", "fetch_url", "PDFParser", "parse_pdf"]