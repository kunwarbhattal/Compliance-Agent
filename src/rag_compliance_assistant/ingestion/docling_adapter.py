"""Docling-backed conversion for structured document formats."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any


class DoclingUnavailableError(RuntimeError):
    """Raised when the optional Docling dependency is not installed."""


class DoclingConversionError(RuntimeError):
    """Raised when Docling cannot convert a source document."""


@lru_cache(maxsize=1)
def _get_converter() -> Any:
    """Create one converter lazily so plain-text ingestion stays lightweight."""

    try:
        from docling.document_converter import DocumentConverter
    except ImportError as exc:
        raise DoclingUnavailableError(
            "Docling support requires the optional 'documents' dependency. "
            "Install it with: python -m pip install -e \".[documents]\""
        ) from exc
    return DocumentConverter()


def convert_with_docling(path: Path) -> str:
    """Convert a supported file to normalized Markdown using Docling."""

    converter = _get_converter()
    try:
        result = converter.convert(path)
        text = result.document.export_to_markdown().strip()
    except Exception as exc:
        raise DoclingConversionError(f"Docling could not convert {path.name}: {exc}") from exc

    if not text:
        raise DoclingConversionError(f"Docling produced no text for {path.name}")
    return text
