"""Chaîne de requête : récupération -> réponse extractive avec citations."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .config import Settings, settings as default_settings
from .guardrails import REFUSAL_MESSAGE, check_answer
from .retrieve import Hit, HybridRetriever, tokenize


ANSWER_STOPWORDS = {
    "a", "au", "aux", "avec", "ce", "ces", "dans", "de", "des", "du", "elle",
    "en", "et", "est", "il", "la", "le", "les", "leur", "lui", "ma", "mais",
    "me", "mes", "mon", "ne", "nos", "notre", "nous", "on", "ou", "par", "pas",
    "pour", "qu", "que", "quel", "quelle", "quelles", "quels", "qui", "sa", "se",
    "ses", "son", "sur", "ta", "te", "tes", "ton", "tu", "un", "une", "vos",
    "votre", "vous", "y", "à", "ça", "cette", "comme", "comment", "où",
    "في", "من", "على", "إلى", "عن", "ما", "هل", "كيف", "هو", "هي", "هذا",
    "هذه", "ذلك", "التي", "الذي", "أو", "مع", "متى", "كم",
}
MAX_ANSWER_SENTENCES = 3
RESPONSE_TERMS = {"réponse", "réponses", "répondre", "répond", "répondu", "répondent"}


def _source_sentences(text: str) -> list[str]:
    text = " ".join(text.split())
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?؟؛;])\s+", text)
        if sentence.strip()
    ]


def build_extractive_answer(question: str, hits: list[Hit]) -> str:
    """Select query-relevant source sentences without paraphrasing them."""
    query_terms = set(tokenize(question)) - ANSWER_STOPWORDS
    if not query_terms:
        query_terms = set(tokenize(question))
    minimum_overlap = 1 if len(query_terms) == 1 else max(2, (len(query_terms) + 1) // 2)
    asks_response_deadline = "délai" in query_terms and bool(query_terms & RESPONSE_TERMS)

    candidates: list[tuple[int, int, int, str]] = []
    for source_number, hit in enumerate(hits, start=1):
        for sentence_number, sentence in enumerate(_source_sentences(hit.chunk.text)):
            sentence = sentence.strip()
            sentence_terms = set(tokenize(sentence))
            if asks_response_deadline and not (
                "délai" in sentence_terms and sentence_terms & RESPONSE_TERMS
            ):
                continue
            overlap = len(query_terms & sentence_terms)
            if sentence and overlap >= minimum_overlap:
                candidates.append((overlap, -source_number, -sentence_number, sentence))

    if candidates:
        candidates.sort(reverse=True)
        selected: list[tuple[str, int]] = []
        seen: set[str] = set()
        for _, negative_source, _, sentence in candidates:
            source_number = -negative_source
            normalized = " ".join(sentence.casefold().split())
            if normalized in seen:
                continue
            seen.add(normalized)
            selected.append((sentence, source_number))
            if len(selected) == MAX_ANSWER_SENTENCES:
                break
    else:
        first_sentence = _source_sentences(hits[0].chunk.text)[0]
        selected = [(first_sentence, 1)]

    lines = ["Synthèse extraite des passages retrouvés :", ""]
    lines.extend(f"- {sentence} [S{source_number}]" for sentence, source_number in selected)
    return "\n".join(lines)


@dataclass
class Answer:
    question: str
    answer: str
    refused: bool
    reason: str = ""
    sources: list[Hit] = field(default_factory=list)
    cited: list[int] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answer": self.answer,
            "refused": self.refused,
            "reason": self.reason,
            "cited": self.cited,
            "sources": [
                {
                    "ref": f"S{i}",
                    "label": h.chunk.label(),
                    "doc_id": h.chunk.doc_id,
                    "article": h.chunk.article,
                    "page": h.chunk.page,
                    "text": h.chunk.text,
                    "score": round(h.score, 5),
                }
                for i, h in enumerate(self.sources, start=1)
            ],
        }


class RAGPipeline:
    def __init__(
        self,
        retriever: HybridRetriever,
        top_k: int = 5,
        candidates: int = 20,
    ):
        self.retriever, self.top_k, self.candidates = retriever, top_k, candidates

    def ask(self, question: str, filters: dict | None = None, top_k: int | None = None) -> Answer:
        hits = self.retriever.search(question, top_k or self.top_k, self.candidates, filters)
        if not hits:
            return Answer(question, REFUSAL_MESSAGE, True, "aucun passage trouvé")
        raw = build_extractive_answer(question, hits)
        guard = check_answer(raw, hits)
        if guard.refused:
            return Answer(question, REFUSAL_MESSAGE, True, guard.reason, hits)
        return Answer(question, raw, False, "", hits, guard.cited)


def load_pipeline(cfg: Settings = default_settings) -> RAGPipeline:
    """Assemble la chaîne déterministe à partir de l'index construit par « ingest »."""
    from .index import ChromaDense, Embedder, load_chunks
    from .retrieve import CrossEncoderReranker

    chunks = load_chunks(cfg.index_dir)
    dense = ChromaDense(cfg.index_dir, Embedder(cfg.embedding_model, cfg.embedding_threads))
    reranker = CrossEncoderReranker(cfg.reranker_model) if cfg.reranker_model else None
    retriever = HybridRetriever(chunks, dense, reranker)
    return RAGPipeline(retriever, cfg.top_k, cfg.candidates)
