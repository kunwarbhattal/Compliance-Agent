from __future__ import annotations

from pathlib import Path

from rag_compliance_assistant.domain.models import Chunk, GuardrailResult, RetrievedChunk
from rag_compliance_assistant.observability.traces import TraceStore


def test_trace_preserves_policy_and_version_identity(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "traces.db")
    chunk = Chunk(
        id="chk_1",
        document_id="doc_1",
        source="access_control.md",
        title="Access Control",
        text="Review access monthly.",
        chunk_index=0,
        metadata={
            "policy_id": "policy_123",
            "version_id": "policy_123_v_abc",
            "relative_path": "policies/access_control.md",
        },
    )

    store.record(
        query="How often is access reviewed?",
        answer="Access is reviewed monthly.",
        model_provider="mock",
        embedding_provider="mock",
        guardrail=GuardrailResult(allowed=True, decision="allow"),
        confidence="high",
        retrieved_chunks=[RetrievedChunk(chunk=chunk, score=0.9, overlap_terms=2)],
    )

    trace = store.list_recent()[0]
    source = trace.retrieved_sources[0]
    assert source["policy_id"] == "policy_123"
    assert source["version_id"] == "policy_123_v_abc"
    assert source["relative_path"] == "policies/access_control.md"
