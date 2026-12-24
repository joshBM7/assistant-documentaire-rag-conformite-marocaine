from conftest import make_chunks
from ragconf.guardrails import REFUSAL_MESSAGE, check_answer
from ragconf.pipeline import RAGPipeline, build_extractive_answer
from ragconf.retrieve import Hit, HybridRetriever


def hits():
    return [Hit(c, 1.0) for c in make_chunks()[:3]]


def test_valid_cited_answer_passes():
    g = check_answer("Le responsable doit informer la personne [S1]. Le délai est limité [S2].", hits())
    assert not g.refused and g.cited == [1, 2]


def test_refusal_token():
    assert check_answer("INSUFFISANT", hits()).refused
    assert check_answer("  insuffisant : rien dans les extraits", hits()).refused


def test_no_citation_is_refused():
    assert check_answer("Le délai est de trente jours.", hits()).refused


def test_out_of_range_citation_is_refused():
    assert check_answer("Voir [S9].", hits()).refused
    assert check_answer("Voir [S0].", hits()).refused


def test_invented_article_is_refused():
    g = check_answer("Selon l'article 42, le délai est de 30 jours [S3].", hits())
    assert g.refused and "42" in g.reason


def test_article_present_in_context_is_accepted():
    assert not check_answer("L'article 5 prévoit un délai de trente jours [S3].", hits()).refused


def test_extractive_answer_selects_relevant_sentences_and_cites_the_source():
    answer = build_extractive_answer("Quel délai de réponse ?", hits())
    assert "délai de trente jours" in answer
    assert "[S3]" in answer
    assert "[S1]" not in answer and "[S2]" not in answer


def test_extractive_answer_keeps_sentences_wrapped_across_lines():
    source = Hit(make_chunks()[2], 1.0)
    source.chunk.text = "Le délai de réponse est de trente\njours après réception."
    answer = build_extractive_answer("délai de réponse", [source])
    assert "Le délai de réponse est de trente jours après réception." in answer


class StubDense:
    def search(self, query, n, where=None):
        return []


def make_pipeline():
    return RAGPipeline(HybridRetriever(make_chunks(), StubDense()), top_k=3)


def test_pipeline_returns_retrieved_text_with_citations():
    ans = make_pipeline().ask("délai de réponse à une demande d'accès à l'information")
    assert not ans.refused and ans.cited == [1]
    assert ans.sources[0].chunk.doc_id == "L2"
    assert ans.sources[0].chunk.text in ans.answer
    assert "[S1]" in ans.answer
    d = ans.to_dict()
    assert d["sources"][0]["ref"] == "S1" and "art. 5" in d["sources"][0]["label"]


def test_pipeline_refuses_when_nothing_is_retrieved():
    ans = make_pipeline().ask("zzzz qqqq")
    assert ans.refused and ans.answer == REFUSAL_MESSAGE


def test_pipeline_answer_is_deterministic():
    query = "délai de réponse accès information"
    assert make_pipeline().ask(query).answer == make_pipeline().ask(query).answer
