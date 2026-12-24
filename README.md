# Assistant documentaire RAG – conformité des documents publics

Projet EMSI — Joshua-Phil-Lilan BAYONNE-MANGA · Djamila HACHIMI SOBA

Implémentation de l'architecture décrite dans le document « Dataset · Cahier des charges · Périmètre et architecture ».

```
Sources PDF -> extraction/OCR -> nettoyage -> chunking par article -> embeddings -> ChromaDB + BM25
Question -> recherche hybride (RRF) [+ reranking] -> extraits textuels [S#] -> garde-fous -> réponse sourcée
Document soumis + texte de référence -> exigences -> verdict par exigence (conforme / non conforme / non déterminé)
```

## Structure

| Fichier | Rôle |
|---|---|
| `ragconf/extract.py` | Extraction PDF (PyMuPDF), OCR de secours (Tesseract), nettoyage |
| `ragconf/chunking.py` | Découpage par article (FR et AR), pages d'origine, passages longs avec chevauchement |
| `ragconf/ingest.py` | Lecture de `data/inventaire.csv` et production des passages |
| `ragconf/index.py` | Embeddings multilingues + index ChromaDB |
| `ragconf/retrieve.py` | BM25 + dense, fusion RRF, filtres (domaine, statut…), reranking optionnel |
| `ragconf/pipeline.py` | Réponse extractive déterministe, application des garde-fous |
| `ragconf/guardrails.py` | Citations obligatoires, article inventé détecté, refus par défaut |
| `ragconf/compliance.py` | Extraction d'exigences explicites et vérification textuelle prudente |
| `ragconf/evaluate.py` | Métriques de récupération, citations, refus ; export compatible RAGAS |
| `ragconf/api.py`, `app.py` | API FastAPI et interface Streamlit |

## Interface

L'interface propose un tableau de bord avec les indicateurs du corpus, une bibliothèque filtrable et exportable par type/domaine/statut, une page d'analyse de couverture et un vérificateur de conformité. La page **Sondage** recueille une note et un thème d'intérêt sans demander d'identité ni de commentaire libre ; les réponses sont enregistrées localement dans `data/survey.sqlite3`. Une icône robot animée ouvre le chat avec des questions suggérées ; les réponses restent extractives et liées à leurs sources.

## Installation

```bash
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Le chatbot est déterministe : la recherche hybride BM25 + embeddings retrouve les passages, puis le système en extrait jusqu'à trois phrases correspondant aux termes de la question et ajoute leurs citations. Il ne paraphrase pas et n'appelle aucun LLM, aucune API de génération ; Ollama et une clé API ne sont pas nécessaires. La première indexation peut télécharger le modèle d'embeddings configuré.

L'encodage des requêtes est réglé à un thread CPU par défaut pour éviter une forte surcharge sur les petits lots (`EMBEDDING_THREADS=1`). Augmenter cette valeur si l'indexation est réalisée sur une machine plus puissante.

L'OCR nécessite Tesseract avec les langues `fra` et `ara` (inclus dans l'image Docker). Sans Tesseract, les PDF natifs fonctionnent normalement.

## Utilisation

1. **Corpus** : placer les textes officiels dans `data/raw/<doc_id>.pdf` et décrire chaque document dans `data/inventaire.csv`
   (colonnes obligatoires : `doc_id, titre, type, statut, langue, domaine`). Vérifier le statut (en vigueur / abrogé) de chaque texte sur la source officielle.
2. **Indexation** : `python -m ragconf.cli ingest`
3. **Question** : `python -m ragconf.cli ask "Quel délai pour appliquer les mesures des articles 10 à 13 de la loi 31-13 ?"`
4. **Conformité** : `python -m ragconf.cli compliance mon_document.pdf --ref loi_09_08`
5. **API + interface** :
   ```bash
   uvicorn ragconf.api:app --port 8000
   streamlit run app.py
   ```
   ou `docker compose up --build`.
6. **Évaluation** : copier `data/eval/questions.template.jsonl` vers `data/eval/questions.jsonl`, le remplir (50 à 100 questions, catégories `factuelle`, `synthese`, `conformite`, `sans_reponse`), puis `python -m ragconf.cli eval`.
   `data/eval/resultats.jsonl` contient `question / answer / contexts / ground_truth`, utilisables directement avec RAGAS (fidélité, pertinence).

## Tests

```bash
pytest -q
```
Les tests utilisent des dépendances factices pour la recherche ; ils ne téléchargent aucun modèle et n'appellent aucune API.

## Réglages (variables d'environnement)

`EMBEDDING_MODEL` (défaut `intfloat/multilingual-e5-small`, alternative `BAAI/bge-m3`), `EMBEDDING_THREADS` (défaut `1`), `RERANKER_MODEL` (vide = désactivé, ex. `BAAI/bge-reranker-v2-m3`), `TOP_K`, `CANDIDATES`, `CHUNK_MAX_CHARS`, `CHUNK_OVERLAP`.

## Limites connues

- Les garde-fous vérifient les citations `[S#]` et les numéros d'articles mentionnés, mais ne garantissent pas que chaque phrase soit fidèle à sa source : relire un échantillon et mesurer la fidélité avec RAGAS.
- Le chatbot ne paraphrase pas : il extrait jusqu'à trois phrases des passages retrouvés selon le recouvrement lexical avec la question. La vérification de conformité ne détecte automatiquement que les exigences explicitement formulées et ne marque conforme qu'une correspondance textuelle exacte ; une reformulation est classée « non déterminée » pour éviter les conclusions non étayées.
- Le contrôle de conformité repère les extraits du document par recherche lexicale (BM25) ; un document qui reformule fortement une exigence peut recevoir « non déterminé ».
- Le découpage par article suppose que chaque article commence en début de ligne (`Article N`, `المادة N`). Tableaux et annexes sont découpés par paragraphes.
- Aucune donnée du corpus n'est fournie : les textes doivent être téléchargés depuis les sources officielles.
- Aide à la décision uniquement, pas un avis juridique.
