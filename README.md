# Insurance AI Assistant

Internal RAG-based legal assistant for an insurance company in Kazakhstan.

The system allows employees to ask questions about uploaded insurance-related legal documents and receive source-grounded answers with retrieved legal references. Admin users can upload, process, archive, delete, and monitor documents, question logs, and feedback.

---

## 1. Project Purpose

The goal of this project is to provide an internal AI assistant that helps insurance company employees quickly find relevant legal norms from uploaded insurance-related legal documents.

The assistant must answer only from uploaded and processed documents.

It is not an official legal authority and does not replace professional legal review.

---

## 2. Current Status

The project is currently a working backend + frontend MVP.

Implemented:

- FastAPI backend
- PostgreSQL database
- pgvector vector storage/search foundation
- SQLAlchemy models
- Alembic migrations
- Docker Compose setup
- Safe DOCX upload
- DOCX parsing
- Legal chunking by chapters and articles
- Document management
- Keyword search
- Vector search
- Hybrid retrieval
- Chat query expansion
- Legal intent reranking
- Article-level source deduplication
- Chat source score transparency
- Deterministic source-grounded answer generation
- Embedding provider abstraction
- Force rebuild embeddings endpoint
- Optional real multilingual sentence-transformers runtime mode
- LLM provider abstraction
- Optional OpenAI-compatible external LLM provider support
- JWT authentication
- Employee/admin roles
- Feedback collection
- Admin question logs
- Admin feedback review
- React + TypeScript frontend
- Employee documents UI
- Employee chat UI
- Source cards UI
- Source citation strip
- Feedback submission UI
- Admin document management UI
- Admin logs and feedback UI
- Frontend automated tests with Vitest and React Testing Library

Current verification status:

```text
Backend tests: 81 passed
Frontend tests: 24 passed
Frontend build: passed
Manual QA: passed
```

---

## 3. Technology Stack

### Backend

- Python 3.12
- FastAPI
- PostgreSQL
- pgvector
- SQLAlchemy
- Alembic
- Pydantic settings
- python-docx
- python-jose
- JWT authentication
- Docker Compose
- pytest

### Frontend

- React
- TypeScript
- Vite
- React Router
- Native Fetch API
- Vitest
- React Testing Library
- Global CSS stylesheet

### Development Tools

- Postman
- Docker Desktop
- PowerShell
- Browser DevTools

---

## 4. User Roles

The system currently supports two roles:

```text
employee
admin
```

### Employee

Employees can:

- login
- view active documents
- view chunks of active documents
- ask legal questions
- view source-grounded answers
- view retrieved source cards
- submit feedback for answers
- use authenticated search/retrieval/chat flows

Employees cannot:

- upload documents
- process documents
- archive documents
- delete documents
- rebuild embeddings
- access admin logs
- access admin feedback registry
- access admin document management

### Admin

Admins can:

- do everything employees can do
- upload documents
- process one document
- process all eligible documents
- archive documents
- delete documents
- rebuild embeddings
- view all question logs
- view question log details
- view readable used sources and raw used sources JSON
- view feedback registry

---

## 5. Project Structure

```text
insurance-ai-assistant/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── prompts/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── security/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── alembic/
│   ├── scripts/
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── test/
│   │   ├── types/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── data/
├── docs/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 6. Run The Project

The project has two parts:

1. Backend runs through Docker Compose.
2. Frontend runs through Vite.

Use two terminals.

---

## 7. Start Backend

From the project root:

```bash
cd insurance-ai-assistant
docker compose up --build -d
```

Run database migrations:

```bash
docker compose exec backend alembic upgrade head
```

Create or update local development users:

```bash
docker compose exec backend python scripts/create_dev_user.py
```

Run backend tests in deterministic mode:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

Expected current result:

```text
81 passed
```

Warnings from `python-jose` about `datetime.utcnow()` may appear. They come from the dependency and do not currently break the project.

Backend URL:

```text
http://localhost:8000
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "insurance-ai-assistant-backend"
}
```

---

## 8. Start Frontend

Open a second terminal.

From the frontend folder:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

Run frontend tests:

```bash
npm test
```

Expected current result:

```text
24 passed
```

Build frontend:

```bash
npm run build
```

Expected result:

```text
built successfully
```

---

## 9. Development Accounts

The script `backend/scripts/create_dev_user.py` creates or updates two local development users.

### Admin

```text
email: admin@example.com
password: admin123
role: admin
```

### Employee

```text
email: employee@example.com
password: employee123
role: employee
```

These accounts are for local development only.

Do not use these credentials in production.

---

## 10. Environment Variables

Example values are stored in `.env.example`.

Important variables:

```env
DATABASE_HOST=postgres
DATABASE_PORT=5432
DATABASE_NAME=insurance_ai
DATABASE_USER=insurance_user
DATABASE_PASSWORD=insurance_password
DATABASE_URL=postgresql+psycopg2://insurance_user:insurance_password@postgres:5432/insurance_ai

APP_ENV=development
APP_PORT=8000
UPLOAD_DIR=/app/data/raw

JWT_SECRET_KEY=change-me-in-development
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

EMBEDDING_PROVIDER=deterministic
EMBEDDING_MODEL_NAME=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSION=384

USE_LLM_ANSWER=false
LLM_PROVIDER=deterministic
LLM_MODEL_NAME=
LLM_API_KEY=
LLM_BASE_URL=
LLM_TIMEOUT_SECONDS=30
LLM_TEMPERATURE=0
LLM_MAX_TOKENS=1500
```

Production deployments must use a strong `JWT_SECRET_KEY`.

API keys must never be committed to Git.

`.env.example` should keep deterministic embeddings as the safe default.

---

## 11. Frontend Routes

### Public Route

```text
/login
```

### Authenticated Employee Routes

```text
/chat
/documents
```

### Admin-Only Routes

```text
/admin/documents
/admin/logs
```

Route behavior:

- unauthenticated users are redirected to `/login`
- employees can access `/chat` and `/documents`
- employees cannot access `/admin/documents`
- employees cannot access `/admin/logs`
- admins can access all routes

---

## 12. Frontend Features

### Login Page

The login page allows users to sign in as employee or admin.

It stores the JWT token in local storage and restores the session after page refresh.

### Employee Documents Page

Route:

```text
/documents
```

Employees see only active documents.

Displayed information:

- document title
- file name
- status
- version date
- upload date
- chunk count
- source type

### Chat Page

Route:

```text
/chat
```

Employees and admins can:

- ask a legal question
- select source limit
- view generated answer
- view retrieved source cards
- inspect article number/title
- inspect source preview
- inspect original hybrid retrieval score
- inspect chat reranking score
- inspect citation references
- submit answer feedback

### Admin Documents Page

Route:

```text
/admin/documents
```

Admins can:

- view all documents
- upload DOCX documents
- process one document
- process all eligible documents
- archive documents
- delete documents
- refresh document registry

### Admin Logs Page

Route:

```text
/admin/logs
```

Admins can:

- view saved question logs
- open log details
- view full answer
- view used sources in readable format
- view raw used sources JSON
- view feedback for selected log
- view all feedback entries

---

## 13. Backend API Overview

### Public Endpoints

```text
GET  /health
POST /auth/login
```

### Authenticated Endpoints

```text
GET  /auth/me

POST /chat/ask

GET  /documents
GET  /documents/{document_id}
GET  /documents/{document_id}/chunks

GET  /search
GET  /retrieval/search
GET  /embeddings/search

POST /feedback
```

### Admin-Only Endpoints

```text
POST   /documents/upload
POST   /documents/{document_id}/process
POST   /documents/process-all
POST   /documents/{document_id}/archive
DELETE /documents/{document_id}

POST /embeddings/rebuild

GET /admin/logs
GET /admin/logs/{log_id}
GET /admin/feedback
```

---

## 14. RAG Pipeline

Current RAG pipeline:

```text
DOCX legal documents
↓
safe upload
↓
DOCX paragraph extraction
↓
legal chunking by chapters/articles
↓
PostgreSQL storage
↓
embedding generation
↓
pgvector storage
↓
keyword search
↓
vector search
↓
hybrid retrieval
↓
chat query expansion
↓
legal intent reranking
↓
article-level source deduplication
↓
source-grounded answer generation
↓
answer + sources
↓
feedback
↓
admin logs
```

The chat retrieval layer is intentionally stronger than raw vector search. It expands legal refusal/payment questions with legal-title queries, boosts exact legal sources, and deduplicates repeated chunks from the same document article.

---

## 15. Search And Retrieval

### Keyword Search

```http
GET /search?query=страховой%20случай&limit=10
```

Searches across active legal chunks and document metadata.

### Vector Search

```http
GET /embeddings/search?query=страховой%20случай&limit=10
```

Uses pgvector search over stored embeddings.

### Hybrid Retrieval

```http
GET /retrieval/search?query=страховой%20случай&limit=10
```

Combines keyword and vector retrieval.

### Chat Retrieval

The chat endpoint uses hybrid retrieval plus chat-specific reranking:

```text
larger candidate pool
query expansion
legal refusal/payment intent boost
query-term overlap boost
article-level source deduplication
```

### Rebuild Embeddings

Admin only.

Rebuild missing embeddings:

```http
POST /embeddings/rebuild
```

Force rebuild all embeddings:

```http
POST /embeddings/rebuild?force=true
```

---

## 16. Chat API

### Ask Question

```http
POST /chat/ask
```

Requires authentication.

Request:

```json
{
  "question": "Когда страховщик может отказать в выплате?",
  "limit": 5
}
```

Response includes:

```text
question_log_id
question
answer
sources
retrieval_results_count
```

Expected high-priority sources for this demo question:

```text
Article 839 — ГКРК Глава 40
Article 29 — ОГПОВТС
```

Example source object:

```json
{
  "document_id": "...",
  "document_title": "ГКРК Глава 40",
  "chunk_id": "...",
  "article_number": "839",
  "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
  "chapter_title": "Глава 40. Страхование",
  "preview": "...",
  "final_score": 62.8326,
  "chat_rank_score": 372.8326,
  "rank_position": 1,
  "matched_by": ["keyword", "vector"]
}
```

The default answer generator is deterministic and source-grounded.

External LLM support exists but is disabled by default.

---

## 17. Embedding Providers

Default provider:

```env
EMBEDDING_PROVIDER=deterministic
```

The deterministic provider is stable and test-friendly, but it is not a production semantic embedding model.

A real multilingual embedding model can be configured locally through `.env`:

```env
EMBEDDING_PROVIDER=sentence_transformers
EMBEDDING_MODEL_NAME=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSION=384
```

After changing embedding provider or model, rebuild embeddings:

```bash
curl -X POST "http://localhost:8000/embeddings/rebuild?force=true" \
  -H "Authorization: Bearer <admin_token>"
```

Automated tests should continue to use deterministic embeddings:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

---

## 18. External LLM Provider

The project has an OpenAI-compatible external LLM provider abstraction.

Default mode:

```env
USE_LLM_ANSWER=false
LLM_PROVIDER=deterministic
```

External LLM mode can be enabled later:

```env
USE_LLM_ANSWER=true
LLM_PROVIDER=openai
LLM_MODEL_NAME=<model-name>
LLM_API_KEY=<secret-key>
LLM_BASE_URL=<chat-completions-url>
```

API keys must not be committed or shared.

The system must remain source-grounded even when an external LLM is enabled.

---

## 19. Manual Demo Flow

Recommended demo flow:

1. Start backend.
2. Run migrations.
3. Create development users.
4. Start frontend.
5. Open `http://localhost:5173`.
6. Login as employee: `employee@example.com / employee123`.
7. Confirm employee sees only `Chat` and `Documents`.
8. Open `/documents`.
9. Confirm only active documents are visible.
10. Open `/chat`.
11. Ask: `Когда страховщик может отказать в выплате?`.
12. Confirm answer appears.
13. Confirm source cards appear.
14. Confirm Article 839 and Article 29 appear near the top.
15. Confirm duplicate Article 839 sources are not shown.
16. Submit feedback.
17. Open `/admin/documents` manually as employee.
18. Confirm employee receives `Access denied`.
19. Logout.
20. Login as admin: `admin@example.com / admin123`.
21. Confirm admin sees `Chat`, `Documents`, `Admin Documents`, `Admin Logs`.
22. Open `/admin/documents`.
23. Confirm document registry is visible.
24. Open `/admin/logs`.
25. Confirm question logs are visible.
26. Open a log detail.
27. Confirm answer, readable used sources, raw JSON, and feedback are visible.
28. Confirm feedback registry is visible.

---

## 20. Automated Verification

Run backend tests:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

Expected current result:

```text
81 passed
```

Run frontend tests:

```bash
cd frontend
npm test
```

Expected current result:

```text
24 passed
```

Run frontend build:

```bash
npm run build
```

Expected result:

```text
built successfully
```

---

## 21. Known Development Issues

### PostgreSQL Port Conflict

If Docker fails with:

```text
Bind for 0.0.0.0:5432 failed: port is already allocated
```

Another PostgreSQL container or local PostgreSQL service is already using port `5432`.

Check running containers:

```bash
docker ps --format "table {{.ID}}\t{{.Names}}\t{{.Ports}}"
```

Stop the conflicting container if appropriate:

```bash
docker stop <container_name>
```

Then restart:

```bash
docker compose down
docker compose up --build -d
```

### npm Command From Wrong Folder

Frontend commands must be executed inside:

```text
frontend/
```

Correct:

```bash
cd frontend
npm run build
```

Wrong from the project root:

```bash
npm run build
```

The root folder does not contain `package.json`.

### PowerShell Encoding

PowerShell may display Cyrillic JSON output as garbled characters depending on the terminal code page.

This does not mean backend data is corrupted.

The frontend should render Russian text correctly.

---

## 22. Current MVP Limitations

Implemented but development-oriented:

- frontend UI exists, but it is still MVP-level
- frontend automated tests are implemented with Vitest and React Testing Library
- styling is custom CSS and can be polished further
- default embeddings are deterministic and not production-quality semantic embeddings
- real multilingual embeddings are supported locally but require model download and embedding rebuild
- external LLM support exists but is disabled by default
- source-grounded deterministic answer generation is safe but basic
- admin user management UI is not implemented
- real employee registration is not implemented
- password reset is not implemented
- email verification is not implemented
- OAuth/Keycloak integration is not implemented
- Adilet integration is not implemented
- OCR for scanned documents is not implemented
- production deployment configuration is not included
- production monitoring is not included
- production-grade legal review workflow is not included

Important legal limitations:

- The system answers only from uploaded and processed documents.
- Uploaded documents must be trusted and up to date.
- The answer is not an official legal opinion.
- All important legal decisions must be reviewed by qualified legal professionals.

---

## 23. Legal Disclaimer

This system does not provide official legal advice.

It is an internal assistant that helps retrieve and summarize information from uploaded legal documents.

All important legal decisions must be reviewed by qualified legal professionals.

---

## 24. Completed Milestones

```text
Milestone 1    - Backend foundation
Milestone 2    - Database schema
Milestone 3    - Safe DOCX upload
Milestone 4    - DOCX parsing and legal chunking
Milestone 4.1  - Chapter heading hardening
Milestone 5    - Keyword search API
Milestone 6    - pgvector embeddings foundation
Milestone 7    - Hybrid retrieval API
Milestone 7.1  - Vector score normalization
Milestone 8    - Deterministic source-grounded chat
Milestone 8.1  - Chat-specific retrieval reranking
Milestone 8.2  - Chat source score transparency
Milestone 9    - Embedding provider architecture and force rebuild
Milestone 10   - LLM provider abstraction and prompt builder
Milestone 11   - LLMService wired into /chat/ask
Milestone 12   - Real external OpenAI-compatible LLM provider support
Milestone 13   - JWT authentication and employee/admin roles
Milestone 13.1 - Development users and route protection hardening
Milestone 14   - Document management endpoints
Milestone 15   - Admin logs and feedback endpoints
Milestone 16   - Final docs and demo script foundation
Milestone 16.1 - Missing automated tests for docs-era endpoints
Milestone 17   - React + TypeScript frontend MVP
Milestone 17.5 - Frontend final QA and README update
Milestone 18   - Frontend polish and component cleanup
Milestone 18.1 - Frontend automated tests
Milestone 18.2 - Better source citation formatting
Milestone 19   - Real multilingual embeddings runtime mode
Milestone 20   - Retrieval ranking tuning and regression tests
```

---

## 25. Recommended Next Milestones

Recommended next steps:

```text
Milestone 21 - Documentation and demo hardening
Milestone 22 - Production security hardening
Milestone 23 - Deployment preparation
Milestone 24 - Real LLM answer mode testing
```

---

## 26. Useful Commands

### Backend

```bash
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose exec backend python scripts/create_dev_user.py
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

### Frontend

```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

### Stop Services

```bash
docker compose down
```

### Check Containers

```bash
docker compose ps
docker ps
```

---

## 27. Short Project Summary

Insurance AI Assistant is a local MVP of an internal legal RAG assistant for insurance employees.

It supports:

- authenticated employee and admin users
- legal document upload and processing
- legal chunk retrieval
- source-grounded chat answers
- feedback collection
- admin document management
- admin monitoring of question logs and feedback
- frontend UI for employee and admin flows
- regression-tested chat retrieval ranking

The project is ready for local demonstration and further production-readiness work.
