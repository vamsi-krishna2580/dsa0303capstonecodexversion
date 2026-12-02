# Development progress

## Phase 1 — Architecture and contracts (complete)
- Defined a three-service, local-first architecture and PostgreSQL/pgvector schema.
- Documented REST contracts, deployment topology, risks, and hardware-aware NLP choices.

## Phase 2 — Spring Boot foundation (complete)
- JWT authentication, ownership-aware document APIs, collections, conversations, Flyway migrations, validation, and error handling.

## Phase 3–5 — NLP, retrieval, and analysis (complete)
- FastAPI service implements PDF extraction with page provenance, tokenization, stemming/lemmatization, POS/NER when spaCy model is available, TF-IDF semantic retrieval, grounded extractive QA, summaries, comparison, keywords, and laboratory analysis.

## Phase 6 — React interface (complete)
- Responsive research dashboard with document upload/listing, search, chat, NLP laboratory, comparison, and login/register screens.

## Phase 7 — Verification (in progress)
- Python syntax and API unit tests are included; Java/Maven and frontend checks should be run after dependency installation.

## Phase 8 — Deployment and documentation (complete)
- Docker Compose, Dockerfiles, sample environment, database bootstrap, and README are provided.
