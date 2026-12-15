from __future__ import annotations

from pathlib import Path

import pytest

from rag_compliance_assistant.ingestion import loaders


def test_load_documents_uses_docling_for_structured_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "policy.md").write_text("# Markdown Policy\n\nKeep records.", encoding="utf-8")
    (tmp_path / "policy.pdf").write_bytes(b"synthetic PDF placeholder")

    def fake_convert(path: Path) -> str:
        assert path.name == "policy.pdf"
        return "# PDF Policy\n\nRetain evidence."

    monkeypatch.setattr(loaders, "convert_with_docling", fake_convert)

    documents = loaders.load_documents(tmp_path)

    assert [document.source for document in documents] == ["policy.md", "policy.pdf"]
    assert documents[0].metadata["parser"] == "plain-text"
    assert documents[1].metadata["parser"] == "docling"
    assert documents[1].title == "PDF Policy"
    assert documents[1].text == "# PDF Policy\n\nRetain evidence."


def test_supported_extensions_include_common_docling_formats() -> None:
    assert {".pdf", ".docx", ".pptx", ".xlsx", ".html"}.issubset(
        loaders.SUPPORTED_EXTENSIONS
    )


def test_policy_identity_is_stable_while_version_changes(tmp_path: Path) -> None:
    policy_path = tmp_path / "policies" / "access_control.md"
    policy_path.parent.mkdir()
    policy_path.write_text("# Access Control\n\nReview access quarterly.", encoding="utf-8")

    first = loaders.load_documents(tmp_path)[0]
    policy_path.write_text("# Access Control\n\nReview access monthly.", encoding="utf-8")
    second = loaders.load_documents(tmp_path)[0]

    assert first.metadata["relative_path"] == "policies/access_control.md"
    assert first.metadata["policy_id"] == second.metadata["policy_id"]
    assert first.metadata["version_id"] != second.metadata["version_id"]
    assert first.metadata["content_sha256"] != second.metadata["content_sha256"]
