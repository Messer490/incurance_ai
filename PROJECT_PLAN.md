# Project Plan

This document tracks the milestone-based development plan for the Insurance AI Assistant backend MVP.

The project is an internal RAG-based legal assistant for an insurance company in Kazakhstan. It answers employee questions using uploaded and processed Word documents containing insurance-related legislation.

---

## Current Status

The backend MVP has completed milestones 1–15.

Current system includes:

- FastAPI backend
- PostgreSQL database
- pgvector support
- SQLAlchemy models
- Alembic migrations
- safe DOCX upload
- DOCX parsing
- legal article chunking
- keyword search
- vector search foundation
- hybrid retrieval
- chat-specific reranking
- source-grounded answer generation
- JWT authentication
- employee/admin roles
- document management endpoints
- feedback endpoint
- admin logs
- admin feedback review

The project is still backend-focused. A frontend UI is planned for a future milestone.

---

## Milestone 1 — Project Foundation

Status: completed.

Scope:

- FastAPI backend application startup
- `GET /health`
- Pydantic settings
- SQLAlchemy engine and session setup
- Alembic configuration
- Backend Dockerfile
- Docker Compose with backend and PostgreSQL
- Initial documentation placeholders

Result:

- Backend runs with Docker Compose.
- Health endpoint returns service status.
- PostgreSQL container runs and becomes healthy.
- Basic backend test passes.

---

## Milestone 2 — Database Schema

Status: completed.

Scope:

- SQLAlchemy models
- Alembic initial migration
- Core database tables:
  - `users`
  - `documents`
  - `legal_chunks`
  - `question_logs`
  - `feedback`

Result:

- Database schema is managed through Alembic.
- Core entities for users, documents, chunks, logs, and feedback exist.
- Foreign-key relationships are defined.

---

## Milestone 3 — Safe DOCX Upload

Status: completed.

Scope:

- `POST /documents/upload`
- DOCX upload endpoint
- file name validation
- content type validation
- DOCX header validation
- UUID-based stored filename
- raw file storage under `data/raw`
- document metadata row creation

Result:

- Admin can upload `.docx` legal documents.
- Uploaded files are stored safely.
- Original filename is preserved as metadata.
- Invalid files are rejected.

---

## Milestone 4 — DOCX Parsing and Legal Chunking

Status: completed.

Scope:

- DOCX parser service
- paragraph extraction with `python-docx`
- text normalization
- legal chunker service
- article-based chunking
- fallback paragraph chunking
- chunk persistence
- document status transitions:
  - `uploaded`
  - `processing`
  - `active`
  - `failed`

Result:

- Uploaded DOCX files can be processed into legal chunks.
- Chunks are stored in the `legal_chunks` table.
- Processing is repeatable: old chunks are replaced on reprocessing.

---

## Milestone 4.1 — Legal Chunker Hardening

Status: completed.

Scope:

- improved chapter heading handling
- chapter boundary detection
- multi-paragraph chapter title support
- protection against chapter text being appended to the wrong article

Result:

- Chunking works better for structured Kazakhstan legal documents.
- Articles stay under the correct chapter metadata.

---

## Milestone 5 — Keyword Search API

Status: completed.

Scope:

- `GET /search`
- keyword search over active documents
- search fields:
  - chunk text
  - article title
  - article number
  - document title
  - file name
- simple ranking
- preview generation
- optional filters:
  - `document_id`
  - `article_number`

Result:

- Users can search legal chunks with keyword queries.
- Article number search works.
- Only active documents are searched.

---

## Milestone 6 — pgvector and Embeddings Foundation

Status: completed.

Scope:

- pgvector Docker image
- vector extension migration
- `legal_chunks.embedding`
- embedding service abstraction
- deterministic development embedding provider
- `POST /embeddings/rebuild`
- `GET /embeddings/search`

Result:

- Legal chunks can store vector embeddings.
- Vector search works through pgvector.
- Deterministic provider keeps tests stable.

---

## Milestone 7 — Hybrid Retrieval API

Status: completed.

Scope:

- `GET /retrieval/search`
- combine keyword search and vector search
- merge duplicate chunks
- expose ranking fields:
  - `keyword_score`
  - `vector_score`
  - `final_score`
  - `matched_by`

Result:

- Retrieval combines exact keyword matching and vector similarity.
- Search results are more robust than keyword-only search.

---

## Milestone 7.1 — Vector Score Normalization

Status: completed.

Scope:

- improve vector score conversion
- make hybrid scores more stable
- keep output transparent for debugging

Result:

- Hybrid retrieval scoring became easier to interpret and debug.

---

## Milestone 8 — Source-Grounded Chat Endpoint

Status: completed.

Scope:

- `POST /chat/ask`
- deterministic answer generation
- answer based on retrieved chunks
- return answer with sources
- store question logs

Result:

- Users can ask legal questions.
- Backend returns an answer and source list.
- Answers include a limitation statement.
- Questions and answers are logged.

---

## Milestone 8.1 — Chat Retrieval Quality Hardening

Status: completed.

Scope:

- chat-specific retrieval service
- deterministic reranking
- legal heuristic boosts for important terms
- prioritize more relevant refusal/payment sources

Result:

- For questions such as “Когда страховщик может отказать в выплате?”, the system prioritizes stronger sources such as:
  - ГКРК Глава 40, статья 839
  - ОГПОВТС, статья 29

---

## Milestone 8.2 — Chat Source Score Transparency

Status: completed.

Scope:

- expose original retrieval score
- expose chat reranking score
- expose source rank position

Result:

- Chat source objects include:
  - `final_score`
  - `chat_rank_score`
  - `rank_position`

This improves debugging and demo clarity.

---

## Milestone 9 — Embedding Provider Architecture

Status: completed.

Scope:

- configurable embedding provider
- deterministic provider retained for tests
- sentence-transformers provider boundary
- force rebuild support
- provider metadata in rebuild response

Result:

- Embedding logic can be swapped later.
- `POST /embeddings/rebuild?force=true` can rebuild all chunk embeddings.

---

## Milestone 10 — LLM Provider Abstraction and Prompt Builder

Status: completed.

Scope:

- `LLMService`
- provider protocol
- deterministic provider
- non-implemented guards for future providers
- source-grounded legal prompt builder
- strict prompt construction tests

Result:

- LLM integration architecture exists.
- Prompt building is separated from route logic.
- Default behavior remains deterministic and safe.

---

## Milestone 11 — LLMService Integration into Chat

Status: completed.

Scope:

- `USE_LLM_ANSWER` configuration flag
- route-level switch between:
  - deterministic answer service
  - LLM service
- prompt builder integration
- safe LLM error handling

Result:

- `/chat/ask` can use LLMService when enabled.
- Default behavior remains deterministic when disabled.

---

## Milestone 12 — External OpenAI-Compatible LLM Provider

Status: completed.

Scope:

- OpenAI-compatible chat completions provider
- OpenRouter-compatible provider support
- API key configuration
- base URL configuration
- timeout, temperature, max token settings
- safe error handling
- mocked tests without real network calls

Result:

- The backend can be configured to use a real external LLM later.
- No API key is required for local deterministic mode.
- External LLM is optional and disabled by default.

---

## Milestone 13 — JWT Authentication and Roles

Status: completed.

Scope:

- password hashing
- JWT creation and validation
- `/auth/login`
- `/auth/me`
- current user dependency
- role-based dependencies
- `employee` and `admin` roles
- development user creation script

Result:

- Users can login.
- Protected endpoints require Bearer token.
- Admin-only endpoints reject employees.
- Question logs store authenticated `user_id`.

---

## Milestone 13.1 — Authentication Hardening and Dev User Script

Status: completed.

Scope:

- `scripts/create_dev_user.py`
- JSON login request body
- login response includes user object
- protected route verification
- admin and employee dev users:
  - `admin@example.com / admin123`
  - `employee@example.com / employee123`

Result:

- Manual testing became easier.
- Auth flow works in Postman.
- Dev users can be recreated safely.

---

## Milestone 14 — Document Management Endpoints

Status: completed.

Scope:

- `GET /documents`
- `GET /documents/{document_id}`
- `GET /documents/{document_id}/chunks`
- `POST /documents/{document_id}/archive`
- `DELETE /documents/{document_id}`
- `POST /documents/process-all`
- admin/employee visibility rules
- safe file deletion
- explicit chunk deletion before document deletion

Result:

- Admin can manage document lifecycle.
- Employee can see only active documents.
- Admin sees `source_url`; employee does not.
- Admin can archive and delete test documents.
- Admin can process all eligible uploaded/failed documents.

---

## Milestone 15 — Admin Logs and Feedback Endpoints

Status: completed.

Scope:

- `/chat/ask` returns `question_log_id`
- `POST /feedback`
- `GET /admin/logs`
- `GET /admin/logs/{log_id}`
- `GET /admin/feedback`
- feedback linked to question logs
- admin-only access to logs and feedback list
- employee restriction for admin endpoints

Result:

- Users can submit feedback for answers.
- Admin can review question logs.
- Admin can inspect full answer and used sources.
- Admin can view feedback.
- Feedback count appears in admin logs.

---

## Milestone 16 — Final Documentation and Demo Script

Status: in progress.

Scope:

- update `README.md`
- update `PROJECT_PLAN.md`
- create/update:
  - `docs/architecture.md`
  - `docs/api.md`
  - `docs/rag-pipeline.md`
  - `docs/demo-script.md`
  - `docs/verification-plan.md`
  - `docs/limitations.md`

Result expected:

- Project documentation reflects the current backend MVP.
- Demo flow is clear.
- API behavior is documented.
- Limitations are honestly described.
- Verification steps are repeatable.

---

## Current Verification Status

Automated tests:

```text
72 passed
```

Manual checks completed:

- admin login
- employee login
- `/auth/me`
- document list and detail
- employee/admin visibility
- document archive
- document delete
- process-all
- chat question
- feedback creation
- admin logs
- admin feedback
- employee forbidden checks

---

## Planned Future Milestones

### Milestone 17 — Frontend UI

Planned.

Scope:

- React + TypeScript frontend
- login page
- employee chat page
- source cards
- document list page
- admin upload page
- admin logs page
- feedback UI

---

### Milestone 18 — Production Embeddings and Retrieval Evaluation

Planned.

Scope:

- enable real multilingual embeddings
- rebuild all chunk embeddings
- create benchmark legal questions
- measure retrieval quality
- tune retrieval and reranking

---

### Milestone 19 — External LLM Activation and Evaluation

Planned.

Scope:

- configure real external LLM
- test source-grounded prompt behavior
- evaluate answer faithfulness
- add fallback behavior for provider failure
- compare deterministic vs LLM answers

---

### Milestone 20 — Production Security and Deployment Preparation

Planned.

Scope:

- stronger secret management
- production JWT secret
- HTTPS/reverse proxy planning
- rate limiting
- refresh token strategy
- audit logging
- backup strategy
- CI/CD pipeline

---

### Milestone 21 — Official Legal Source Integration

Planned.

Scope:

- Adilet or official source integration
- document version tracking
- legal update detection
- legal reviewer approval workflow

---

## Final MVP Definition

The backend MVP is considered complete when:

```text
Docker stack starts successfully.
Migrations run successfully.
Development users can be created.
Automated tests pass.
Admin and employee authentication works.
Roles are enforced.
Documents can be uploaded and processed.
Employees can ask legal questions.
Answers include sources.
Feedback can be submitted.
Admins can review logs and feedback.
Admin document management works.
Documentation is complete.
```

Current backend status:

```text
Backend MVP: working
Frontend: not implemented yet
Production deployment: not implemented yet
Official legal source integration: not implemented yet
```