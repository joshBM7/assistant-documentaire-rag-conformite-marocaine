from conftest import make_chunks
from fastapi.testclient import TestClient
from ragconf import api
from ragconf.pipeline import RAGPipeline
from ragconf.retrieve import HybridRetriever


class StubDense:
    def search(self, query, n, where=None):
        return []


def client():
    pipe = RAGPipeline(HybridRetriever(make_chunks(), StubDense()), top_k=3)
    api.get_pipeline = lambda: pipe  # remplace le chargement réel (modèles, index)
    return TestClient(api.app)


def test_health_and_documents():
    c = client()
    assert c.get("/health").json() == {"status": "ok"}
    documents = c.get("/documents").json()
    assert {d["doc_id"] for d in documents} == {"L1", "L2", "L3"}
    assert all(d["passages"] > 0 and d["type"] == "loi" for d in documents)


def test_ask_endpoint():
    c = client()
    r = c.post("/ask", json={"question": "délai de réponse accès information"})
    data = r.json()
    assert r.status_code == 200 and not data["refused"] and data["sources"][0]["ref"] == "S1"
    assert data["sources"][0]["text"] in data["answer"]
    assert c.post("/ask", json={"question": "  "}).status_code == 400


def test_compliance_endpoint_and_validation():
    c = client()
    doc = make_chunks()[0].text.encode()
    r = c.post("/compliance", files={"file": ("doc.txt", doc)}, data={"ref": "L1"})
    assert r.status_code == 200
    assert r.json()["findings"][0]["verdict"] == "conforme"
    assert c.post("/compliance", files={"file": ("doc.txt", doc)}, data={"ref": "nope"}).status_code == 404
    assert c.post("/compliance", files={"file": ("doc.exe", b"x")}, data={"ref": "L1"}).status_code == 415


def test_survey_endpoints_store_anonymous_votes(monkeypatch, tmp_path):
    from ragconf import survey

    monkeypatch.setattr(survey, "SURVEY_DB_PATH", tmp_path / "survey.sqlite3")
    c = client()
    assert c.get("/survey/summary").json()["responses"] == 0
    response = c.post(
        "/survey",
        json={"rating": 5, "helpful": True, "topic": "cybersecurite"},
    )
    assert response.status_code == 200 and response.json() == {"status": "saved"}
    summary = c.get("/survey/summary").json()
    assert summary["responses"] == 1
    assert summary["average_rating"] == 5
    assert summary["helpful_responses"] == 1
    assert summary["topics"] == [{"topic": "cybersecurite", "votes": 1}]
    assert c.post(
        "/survey",
        json={"rating": 6, "helpful": False, "topic": "autre"},
    ).status_code == 422
