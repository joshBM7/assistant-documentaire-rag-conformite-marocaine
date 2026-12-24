"""Vérification déterministe et prudente d'un document par rapport à un texte."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .chunking import chunk_plain_text
from .models import Chunk
from .retrieve import BM25Index

VERDICTS = ("conforme", "non_conforme", "non_determine")

SENTENCE_RE = re.compile(r"(?<=[.!?؟])\s+|\n+")
ARTICLE_HEADING_RE = re.compile(
    r"^\s*(?:article|art\.)\s+(?:premier|1er|\d+(?:\s*[-–]\s*\d+)?"
    r"(?:\s+(?:bis|ter|quater))?)\s*[:.\-–]?\s*|"
    r"^\s*المادة\s+(?:\d+|الأولى)\s*[:.\-–]?\s*",
    re.IGNORECASE,
)
REQUIREMENT_RE = re.compile(
    r"(?<!\w)(?:doit|doivent|est tenu|sont tenus|a l'obligation|ont l'obligation|"
    r"est obligatoire|sont obligatoires|est interdit|il est interdit|ne peut|ne peuvent|"
    r"ne doit pas|ne doivent pas)(?!\w)|"
    r"(?<!\w)(?:يجب|يتعين|يلتزم|تلتزم|يحظر|لا يجوز)(?!\w)",
    re.IGNORECASE,
)


@dataclass
class Requirement:
    id: str
    texte: str
    source_label: str
    source_chunk_id: str


@dataclass
class Finding:
    requirement: Requirement
    verdict: str
    justification: str
    preuves: list[str] = field(default_factory=list)


def _normalized_text(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def extract_requirements(chunks: list[Chunk], max_requirements: int = 30) -> list[Requirement]:
    """Keep verbatim regulatory sentences containing an explicit obligation."""
    if max_requirements <= 0:
        return []

    requirements: list[Requirement] = []
    seen: set[str] = set()
    for chunk in chunks:
        for sentence in SENTENCE_RE.split(chunk.text):
            sentence = ARTICLE_HEADING_RE.sub("", sentence.strip(), count=1)
            normalized = _normalized_text(sentence)
            if not normalized or normalized in seen or not REQUIREMENT_RE.search(sentence):
                continue
            seen.add(normalized)
            requirements.append(
                Requirement(
                    f"E{len(requirements) + 1}",
                    sentence,
                    chunk.label(),
                    chunk.chunk_id,
                )
            )
            if len(requirements) >= max_requirements:
                return requirements
    return requirements


def check_document(
    doc_text: str,
    requirements: list[Requirement],
    top_excerpts: int = 4,
) -> list[Finding]:
    """Only mark verbatim matches compliant; lexical similarity alone stays undetermined."""
    excerpts = chunk_plain_text(doc_text)
    ids = [f"D{i}" for i in range(1, len(excerpts) + 1)]
    ex_map = dict(zip(ids, excerpts))
    index = BM25Index(ids, excerpts)
    normalized_document = _normalized_text(doc_text)
    findings: list[Finding] = []
    for requirement in requirements:
        normalized_requirement = _normalized_text(requirement.texte)
        found = [excerpt_id for excerpt_id, _ in index.search(requirement.texte, top_excerpts)]
        exact_matches = [
            excerpt
            for excerpt in excerpts
            if normalized_requirement and normalized_requirement in _normalized_text(excerpt)
        ]
        if normalized_requirement and normalized_requirement in normalized_document:
            evidence = exact_matches or [ex_map[excerpt_id] for excerpt_id in found[:1]]
            findings.append(
                Finding(
                    requirement,
                    "conforme",
                    "L'exigence figure textuellement dans le document.",
                    evidence,
                )
            )
        elif found:
            findings.append(
                Finding(
                    requirement,
                    "non_determine",
                    "Des passages proches ont été retrouvés, mais aucune correspondance textuelle "
                    "exacte ne permet de conclure automatiquement.",
                    [ex_map[excerpt_id] for excerpt_id in found],
                )
            )
        else:
            findings.append(
                Finding(
                    requirement,
                    "non_determine",
                    "Aucun passage du document ne semble traiter cette exigence.",
                )
            )
    return findings


def findings_to_markdown(findings: list[Finding], reference: str = "") -> str:
    counts = {verdict: sum(f.verdict == verdict for f in findings) for verdict in VERDICTS}
    lines = ["# Rapport de conformité", ""]
    if reference:
        lines += [f"Référentiel : {reference}", ""]
    lines += [
        f"Exigences analysées : {len(findings)} — conformes : {counts['conforme']}, "
        f"non conformes : {counts['non_conforme']}, non déterminées : {counts['non_determine']}",
        "",
        "> Vérification déterministe par correspondance textuelle : une reformulation peut rester "
        "non déterminée. Ce rapport ne remplace pas un avis juridique.",
        "",
    ]
    icon = {"conforme": "✅", "non_conforme": "❌", "non_determine": "❔"}
    for finding in findings:
        lines += [
            f"## {finding.requirement.id} {icon[finding.verdict]} {finding.verdict.replace('_', ' ')}",
            f"**Exigence :** {finding.requirement.texte}",
            f"**Source :** {finding.requirement.source_label}",
            f"**Justification :** {finding.justification}",
        ]
        lines += [f"> {excerpt}" for excerpt in finding.preuves]
        lines.append("")
    return "\n".join(lines)
