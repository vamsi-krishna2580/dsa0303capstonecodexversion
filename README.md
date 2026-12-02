# ScholarScope — Academic Research Assistant

ScholarScope is a local-first academic research platform. It accepts private PDF papers, extracts page-preserving text, performs practical NLP analyses, provides semantic retrieval, and returns evidence-grounded answers with citations.

## Quick start

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open `http://localhost:5173`; API documentation is at `http://localhost:8080/swagger-ui/index.html` and NLP health at `http://localhost:8000/health`.

## Local development

```powershell
# terminal 1
cd nlp-service; python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt; uvicorn app.main:app --reload --port 8000
# terminal 2
cd backend; mvn spring-boot:run
# terminal 3
cd frontend; npm install; npm run dev
```

PostgreSQL with `vector` extension must be available before the backend starts. Configure `SPRING_DATASOURCE_*`, `APP_JWT_SECRET`, `APP_NLP_BASE_URL`, and `APP_UPLOAD_DIR` for local runs.

## What is implemented

- JWT registration/login, BCrypt passwords, role-aware authorization and owner-scoped records.
- PDF-only upload validation, safe UUID storage, processing status, metadata, page-aware extraction, deletion, and collections.
- FastAPI NLP: tokenization, stop words, Porter stemming, lemmatization, N-grams, POS/NER (spaCy when installed), TF-IDF keyword extraction, semantic-style vector search, grounded QA, summaries and comparisons.
- React workspace for research papers, upload, semantic search, cited chat, NLP laboratory and comparison.
- Flyway schema, Docker topology, API contracts and architecture documentation.

## Important operating notes

The shipped NLP engine uses a transparent CPU-only TF-IDF retrieval baseline. It is real information retrieval and gives deterministic scores without silently downloading or sending papers anywhere. To upgrade semantic embeddings, add a SentenceTransformer implementation to the existing `/nlp/v1/search` contract and store its vectors in `document_chunks.embedding`.

For scanned documents, install/configure Tesseract and add its OCR adapter; the current extractor marks low-text PDFs instead of falsely reporting an extraction succeeded. Never use the development JWT secret in production.

## Evaluation

Use a labelled query/chunk set, then calculate Precision@K, Recall@K and MRR from `/api/v1/search/semantic` citations. Citation accuracy is the proportion whose `pageNumber` and quoted passage match the source PDF; answer faithfulness is evaluated by checking each answer claim against its returned sources. Do not report unexecuted metrics as results.

See [architecture documentation](docs/architecture/ARCHITECTURE.md) and `DEVELOPMENT_PROGRESS.md` for implementation status and design decisions.
