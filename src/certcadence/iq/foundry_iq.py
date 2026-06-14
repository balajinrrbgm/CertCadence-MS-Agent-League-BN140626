"""Foundry IQ — grounded, cited, agentic knowledge retrieval.

Live mode: queries an Azure AI Search index (the Foundry IQ knowledge base) using
permission-aware semantic retrieval, returning passages with citations.

Offline mode: performs *agentic* retrieval over the local synthetic markdown
corpus — it decomposes the query into sub-queries, scores passages with a small
BM25-style ranker, and returns the top cited passages. This mirrors the shape of
real Foundry IQ output (sub-query planning + citations) so the reasoning trace is
identical in both modes.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from ..config import KNOWLEDGE_DIR, get_settings
from ..models import Citation, GroundingResult

_WORD = re.compile(r"[a-zA-Z0-9]+")
# Map filename -> stable source id used in citations.
_SOURCE_IDS = {
    "engineering_certification_guide.md": "DOC-CERT-GUIDE",
    "team_learning_report.md": "DOC-TEAM-REPORT",
    "workload_insights_report.md": "DOC-WORKLOAD",
    "az204_study_guide.md": "DOC-AZ204",
    "az400_study_guide.md": "DOC-AZ400",
    "dp203_study_guide.md": "DOC-DP203",
}


def _tokenize(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


class _Passage:
    __slots__ = ("source_id", "title", "text", "tokens")

    def __init__(self, source_id: str, title: str, text: str) -> None:
        self.source_id = source_id
        self.title = title
        self.text = text
        self.tokens = _tokenize(text)


@lru_cache(maxsize=1)
def _corpus() -> list[_Passage]:
    """Split each knowledge doc into heading-delimited passages."""
    passages: list[_Passage] = []
    for path in sorted(Path(KNOWLEDGE_DIR).glob("*.md")):
        source_id = _SOURCE_IDS.get(path.name, path.stem.upper())
        raw = path.read_text(encoding="utf-8")
        # Split on markdown headings to create retrievable chunks.
        chunks = re.split(r"\n(?=#{1,3}\s)", raw)
        for chunk in chunks:
            chunk = chunk.strip()
            if len(chunk) < 40:
                continue
            first_line = chunk.splitlines()[0].lstrip("# ").strip()
            passages.append(_Passage(source_id, first_line[:80], chunk))
    return passages


@lru_cache(maxsize=1)
def _idf() -> dict[str, float]:
    corpus = _corpus()
    df: Counter[str] = Counter()
    for p in corpus:
        for tok in set(p.tokens):
            df[tok] += 1
    n = len(corpus)
    return {tok: math.log(1 + n / (1 + c)) for tok, c in df.items()}


def _score(query_tokens: list[str], passage: _Passage) -> float:
    if not passage.tokens:
        return 0.0
    idf = _idf()
    tf = Counter(passage.tokens)
    length = len(passage.tokens)
    score = 0.0
    for tok in query_tokens:
        if tok in tf:
            # BM25-lite: term frequency saturation * inverse document frequency.
            freq = tf[tok]
            score += idf.get(tok, 0.0) * (freq * 2.2) / (freq + 1.2 * (0.25 + 0.75 * length / 60))
    return score


def plan_sub_queries(query: str, certification: str | None) -> list[str]:
    """Decompose a retrieval goal into focused sub-queries (agentic retrieval)."""
    subs = [query]
    if certification:
        subs.append(f"{certification} skill areas and study guide")
        subs.append(f"role mapping and readiness threshold for {certification}")
    subs.append("study pattern and practice score readiness signals")
    # De-dup while preserving order.
    seen: set[str] = set()
    out: list[str] = []
    for s in subs:
        key = s.lower().strip()
        if key and key not in seen:
            seen.add(key)
            out.append(s)
    return out[:4]


def retrieve(query: str, certification: str | None = None, k: int = 5) -> GroundingResult:
    """Agentic retrieval with sub-query planning and citations."""
    settings = get_settings()
    if settings.foundry_iq_live:
        live = _retrieve_live(query, certification, k)
        if live is not None:
            return live

    sub_queries = plan_sub_queries(query, certification)
    corpus = _corpus()

    # Score every passage against the union of sub-queries; keep best per source.
    scored: list[tuple[float, _Passage]] = []
    for passage in corpus:
        best = 0.0
        for sq in sub_queries:
            best = max(best, _score(_tokenize(sq), passage))
        if best > 0:
            scored.append((best, passage))
    scored.sort(key=lambda x: x[0], reverse=True)

    citations: list[Citation] = []
    seen_titles: set[str] = set()
    context_parts: list[str] = []
    for i, (score, passage) in enumerate(scored):
        if passage.title in seen_titles:
            continue
        seen_titles.add(passage.title)
        ref = f"K{len(citations) + 1}"
        snippet = " ".join(passage.text.split())[:240]
        citations.append(
            Citation(ref=ref, source_id=passage.source_id, title=passage.title, snippet=snippet, score=round(score, 3))
        )
        context_parts.append(f"[{ref}] ({passage.source_id}) {passage.title}: {snippet}")
        if len(citations) >= k:
            break

    return GroundingResult(
        live=False,
        query=query,
        sub_queries=sub_queries,
        citations=citations,
        context="\n".join(context_parts),
    )


def _retrieve_live(query: str, certification: str | None, k: int) -> GroundingResult | None:
    """Live Foundry IQ retrieval via Azure AI Search. Lazy-imported and best-effort."""
    try:  # pragma: no cover - requires Azure credentials
        from azure.identity import DefaultAzureCredential
        from azure.search.documents import SearchClient

        settings = get_settings()
        client = SearchClient(
            endpoint=settings.search_endpoint,
            index_name=settings.search_index,
            credential=DefaultAzureCredential(),
        )
        sub_queries = plan_sub_queries(query, certification)
        citations: list[Citation] = []
        context_parts: list[str] = []
        for sq in sub_queries:
            results = client.search(search_text=sq, top=2, query_type="semantic")
            for doc in results:
                ref = f"K{len(citations) + 1}"
                title = str(doc.get("title", doc.get("source_id", "source")))
                snippet = str(doc.get("content", ""))[:240]
                citations.append(
                    Citation(
                        ref=ref,
                        source_id=str(doc.get("source_id", "DOC")),
                        title=title,
                        snippet=snippet,
                        score=float(doc.get("@search.score", 0.0)),
                    )
                )
                context_parts.append(f"[{ref}] {title}: {snippet}")
                if len(citations) >= k:
                    break
            if len(citations) >= k:
                break
        return GroundingResult(
            live=True, query=query, sub_queries=sub_queries, citations=citations, context="\n".join(context_parts)
        )
    except Exception:
        return None
