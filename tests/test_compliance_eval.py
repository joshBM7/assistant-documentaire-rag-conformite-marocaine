from conftest import make_chunks
from ragconf.compliance import check_document, extract_requirements, findings_to_markdown, Requirement
from ragconf.evaluate import evaluate, summarize
from ragconf.pipeline import RAGPipeline
from ragconf.retrieve import HybridRetriever


def test_extract_requirements_keeps_explicit_obligations_and_source():
    reqs = extract_requirements(make_chunks()[:2])
    assert [r.id for r in reqs] == ["E1", "E2"]
    assert not reqs[0].texte.startswith("Article 1")
    assert "doit informer" in reqs[0].texte
    assert reqs[1].source_chunk_id == "L1::2" and "art. 2" in reqs[1].source_label
    assert extract_requirements(make_chunks()[:2], max_requirements=1) == reqs[:1]
    assert extract_requirements(make_chunks()[:2], max_requirements=0) == []


DOC = """Politique de confidentialité

Nous informons chaque personne concernée de la finalité de la collecte de ses données lors de l'inscription.

Les données sont conservées sans limite de durée."""


def reqs():
    return [
        Requirement("E1", "Nous informons chaque personne concernée de la finalité de la collecte de ses données lors de l'inscription.", "Loi L1, art. 1", "L1::1"),
        Requirement("E2", "Les données doivent être conservées sans limite de durée.", "Loi L1, art. 2", "L1::2"),
        Requirement("E3", "Désigner un délégué xylophone", "Loi L1, art. 9", "L1::9"),
    ]


def test_check_document_only_marks_exact_text_as_compliant():
    f = check_document(DOC, reqs())
    assert f[0].verdict == "conforme" and f[0].preuves
    assert f[1].verdict == "non_determine" and "correspondance textuelle exacte" in f[1].justification
    assert f[2].verdict == "non_determine" and "Aucun passage" in f[2].justification


def test_markdown_report():
    f = check_document(DOC, reqs())
    md = findings_to_markdown(f, "Loi L1")
    assert "conformes : 1" in md and "non déterminées : 2" in md
    assert "E1 ✅" in md and "ne remplace pas un avis juridique" in md


class StubDense:
    def search(self, query, n, where=None):
        return []


def test_evaluate_metrics():
    pipe = RAGPipeline(HybridRetriever(make_chunks(), StubDense()), top_k=1)
    qs = [
        {"id": "a", "categorie": "factuelle", "question": "délai de réponse accès information", "sources": [{"doc_id": "L2", "article": 5}]},
        {"id": "b", "categorie": "factuelle", "question": "durée de conservation finalité", "sources": [{"doc_id": "L2", "article": 5}]},
        {"id": "c", "categorie": "sans_reponse", "question": "zzzz qqqq", "sources": []},
    ]
    rep = evaluate(pipe, qs)
    assert rep["categories"]["factuelle"]["n"] == 2
    assert rep["global"]["retrieval_hit"] == 0.5  # a trouvé L2/5, b non
    assert rep["global"]["citation_ok"] == 0.5
    assert rep["global"]["refus_correct"] == 1.0


def test_summarize_empty_groups_do_not_crash():
    assert summarize([])["global"]["retrieval_hit"] is None
