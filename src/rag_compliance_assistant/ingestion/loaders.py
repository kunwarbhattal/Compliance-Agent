from __future__ import annotations

import hashlib
import re
from pathlib import Path

from rag_compliance_assistant.domain.models import Document
from rag_compliance_assistant.ingestion.docling_adapter import convert_with_docling

PLAIN_TEXT_EXTENSIONS = {".md", ".txt"}
DOCLING_EXTENSIONS = {
    ".adoc",
    ".asciidoc",
    ".bmp",
    ".csv",
    ".doc",
    ".docx",
    ".epub",
    ".htm",
    ".html",
    ".jpeg",
    ".jpg",
    ".odg",
    ".odp",
    ".ods",
    ".odt",
    ".pdf",
    ".png",
    ".ppt",
    ".pptx",
    ".rtf",
    ".tif",
    ".tiff",
    ".webp",
    ".xls",
    ".xlsx",
}
SUPPORTED_EXTENSIONS = PLAIN_TEXT_EXTENSIONS | DOCLING_EXTENSIONS


def stable_document_id(source: str, text: str) -> str:
    digest = hashlib.sha1(f"{source}\n{text}".encode()).hexdigest()
    return f"doc_{digest[:12]}"


def stable_policy_id(source: str) -> str:
    """Return a stable logical policy ID for one relative source path."""

    normalized_source = source.replace("\\", "/").strip().lower()
    digest = hashlib.sha1(normalized_source.encode()).hexdigest()
    return f"policy_{digest[:12]}"


def content_sha256(text: str) -> str:
    """Return the hash of normalized extracted content for version tracking."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_version_id(policy_id: str, text: str) -> str:
    """Return a stable version ID for a policy's extracted content."""

    return f"{policy_id}_v_{content_sha256(text)[:12]}"


def extract_title(path: Path, text: str) -> str:
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line.strip())
        if match:
            return match.group(1).strip()
    return path.stem.replace("_", " ").replace("-", " ").title()


def _read_document(path: Path) -> tuple[str, str]:
    if path.suffix.lower() in PLAIN_TEXT_EXTENSIONS:
        return path.read_text(encoding="utf-8").strip(), "plain-text"
    return convert_with_docling(path), "docling"


def load_documents(directory: Path) -> list[Document]:
    """Load plain-text files and Docling-supported documents from a directory."""

    if not directory.exists():
        raise FileNotFoundError(f"Document directory does not exist: {directory}")

    documents: list[Document] = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        text, parser = _read_document(path)
        if not text:
            continue
        source = path.name
        relative_source = path.relative_to(directory).as_posix()
        policy_id = stable_policy_id(relative_source)
        documents.append(
            Document(
                id=stable_document_id(relative_source, text),
                source=source,
                title=extract_title(path, text),
                text=text,
                metadata={
                    "path": str(path),
                    "relative_path": relative_source,
                    "extension": path.suffix.lower(),
                    "parser": parser,
                    "policy_id": policy_id,
                    "version_id": stable_version_id(policy_id, text),
                    "content_sha256": content_sha256(text),
                },
            )
        )
    return documents
