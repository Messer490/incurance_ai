# Architecture

This document describes the current backend architecture of the Insurance AI Assistant MVP.

The system is an internal RAG-based legal assistant for an insurance company in Kazakhstan. It answers employee questions using uploaded and processed Word documents containing insurance-related legislation.

---

## 1. High-Level Architecture

```text
Employee / Admin
        |
        v
Postman / Future React UI
        |
        v
FastAPI Backend
        |
        +--> Authentication and Role Checks
        |
        +--> Document Management
        |
        +--> DOCX Parsing and Legal Chunking
        |
        +--> Search and Retrieval
        |
        +--> Chat Answer Generation
        |
        +--> Feedback and Admin Logs
        |
        v
PostgreSQL + pgvector
```

The backend is the main implemented part of the current MVP.

The frontend is planned for a future milestone.

---

## 2. Main Components

The backend is organized into clear layers:

```text
api/
    FastAPI route handlers

schemas/
    Pydantic request/response models

models/
    SQLAlchemy database models

repositories/
    Database access logic

services/
    Business logic and processing logic

security/
    JWT, password hashing, auth dependencies, role checks

prompts/
    Prompt-building logic for future LLM usage

utils/
    Utility functions such as file validation
```

This separation keeps route handlers thin and avoids putting business logic directly inside API endpoints.

---

## 3. Runtime Architecture

```text
Client
  |
  | HTTP request
  v
FastAPI route
  |
  | Depends(...)
  v
Authentication / authorization layer
  |
  | calls
  v
Service layer
  |
  | calls
  v
Repository layer
  |
  | SQLAlchemy
  v
PostgreSQL / pgvector
```

Example request flow for chat:

```text
POST /chat/ask
  |
  v
Validate JWT token
  |
  v
Identify current user
  |
  v
Run chat retrieval
  |
  v
Retrieve relevant chunks
  |
  v
Rerank results for chat quality
  |
  v
Build source-grounded answer
  |
  v
Save question log
  |
  v
Return answer + sources + question_log_id
```

---

## 4. User Roles

The system currently supports two roles:

```text
employee
admin
```

### Employee

Employees can:

```text
login
ask questions
view active documents
view chunks of active documents
use search/retrieval endpoints
submit feedback for their own question logs
```

Employees cannot:

```text
upload documents
process documents
archive documents
delete documents
rebuild embeddings
view admin logs
view all feedback
```

### Admin

Admins can:

```text
do everything employees can do
upload documents
process documents
process all eligible documents
archive documents
delete documents
rebuild embeddings
view question logs
view feedback
```

---

## 5. Authentication Architecture

Authentication uses JWT Bearer tokens.

```text
POST /auth/login
        |
        v
Verify email/password
        |
        v
Create JWT access token
        |
        v
Client sends token in Authorization header
```

Protected requests use:

```http
Authorization: Bearer <access_token>
```

The backend validates:

```text
token signature
token type
token expiration
user existence
user active status
user role
```

Role protection is handled through FastAPI dependencies such as:

```text
get_current_user
require_admin
require_roles(...)
```

---

## 6. Database Architecture

The current database uses PostgreSQL with pgvector.

Main tables:

```text
users
documents
legal_chunks
question_logs
feedback
alembic_version
```

### users

Stores authenticated users.

Important fields:

```text
id
email
hashed_password
full_name
role
is_active
created_at
updated_at
```

### documents

Stores uploaded legal documents.

Important fields:

```text
id
title
file_name
source_type
source_url
version_date
status
uploaded_by_id
uploaded_at
created_at
updated_at
```

Document statuses include:

```text
uploaded
processing
active
failed
archived
```

### legal_chunks

Stores legal text chunks extracted from documents.

Important fields:

```text
id
document_id
chunk_index
chapter_title
article_number
article_title
clause_number
text
text_hash
embedding
chunk_metadata
created_at
updated_at
```

The `embedding` column uses pgvector.

### question_logs

Stores user questions and generated answers.

Important fields:

```text
id
user_id
question
answer
used_sources
created_at
```

### feedback

Stores user feedback for generated answers.

Important fields:

```text
id
question_log_id
user_id
rating
comment
created_at
```

---

## 7. Document Lifecycle

```text
uploaded
   |
   | process document
   v
processing
   |
   | success
   v
active
   |
   | archive
   v
archived
```

Failure path:

```text
uploaded / processing / active
   |
   | processing error
   v
failed
```

Delete path:

```text
any document
   |
   | admin delete
   v
document row deleted
legal_chunks deleted
stored file deleted if safe
```

---

## 8. Document Processing Pipeline

```text
Admin uploads DOCX
        |
        v
Validate file name, extension, content type, header
        |
        v
Save file under UPLOAD_DIR with UUID filename
        |
        v
Create documents row with status uploaded
        |
        v
Admin processes document
        |
        v
Extract paragraphs with python-docx
        |
        v
Split text into legal chunks by chapter/article structure
        |
        v
Delete old chunks for repeatable processing
        |
        v
Insert new legal_chunks
        |
        v
Set document status active
```

The pipeline is repeatable: processing the same document again replaces old chunks with newly generated chunks.

---

## 9. Legal Chunking Architecture

The legal chunker is rule-based.

It detects legal headings such as:

```text
Глава 40. Страхование
Статья 803. Договор страхования
Статья 809-1. Накопительное страхование
```

The chunker stores metadata such as:

```text
chapter_title
article_number
article_title
chunk_type
part
total_parts
```

Large articles can be split into multiple parts.

If article headings are not detected, the system falls back to paragraph-based chunking.

---

## 10. Embedding Architecture

The system supports embedding providers through an abstraction.

Default provider:

```text
deterministic
```

This provider is stable for local development and tests, but it is not production-quality semantic embedding.

The architecture is prepared for real multilingual embeddings:

```text
EmbeddingService
        |
        v
EmbeddingProvider interface
        |
        +--> DeterministicHashEmbeddingProvider
        |
        +--> SentenceTransformersEmbeddingProvider
```

Embeddings are stored in:

```text
legal_chunks.embedding
```

Vector search is powered by:

```text
PostgreSQL + pgvector
```

---

## 11. Search Architecture

The project currently has three retrieval layers.

### Keyword Search

Endpoint:

```http
GET /search
```

Searches:

```text
legal_chunks.text
legal_chunks.article_title
legal_chunks.article_number
documents.title
documents.file_name
```

Only active documents are searched.

### Vector Search

Endpoint:

```http
GET /embeddings/search
```

Uses pgvector distance search over chunk embeddings.

Only active documents with non-null embeddings are searched.

### Hybrid Retrieval

Endpoint:

```http
GET /retrieval/search
```

Combines:

```text
keyword search
vector search
duplicate merging
hybrid scoring
```

Each result includes:

```text
keyword_score
vector_score
final_score
matched_by
```

---

## 12. Chat Retrieval Architecture

The chat endpoint does not use raw retrieval results directly.

It uses chat-specific reranking.

```text
User question
    |
    v
Hybrid retrieval
    |
    v
ChatRetrievalService reranking
    |
    v
Top ranked legal sources
    |
    v
AnswerService or LLMService
```

The reranker boosts legal chunks that match important legal terms in:

```text
article_title
preview
document context
```

Each chat source includes:

```text
final_score
chat_rank_score
rank_position
matched_by
```

This makes ranking transparent during debugging and demos.

---

## 13. Answer Generation Architecture

The default answer generation is deterministic and source-grounded.

```text
retrieved sources
        |
        v
AnswerService
        |
        v
draft legal answer with source snippets
```

The system also includes an LLM provider abstraction:

```text
LLMService
        |
        +--> deterministic provider
        |
        +--> OpenAI-compatible provider
        |
        +--> OpenRouter-compatible provider
```

External LLM usage is disabled by default:

```env
USE_LLM_ANSWER=false
LLM_PROVIDER=deterministic
```

If enabled, the system builds a strict source-grounded prompt using:

```text
LegalPromptBuilder
```

---

## 14. Feedback and Admin Logs Architecture

When a user asks a question:

```text
POST /chat/ask
        |
        v
question + answer + used_sources saved in question_logs
        |
        v
response returns question_log_id
```

The user can then submit feedback:

```text
POST /feedback
        |
        v
feedback linked to question_log_id
```

Admins can inspect:

```text
GET /admin/logs
GET /admin/logs/{log_id}
GET /admin/feedback
```

This supports:

```text
auditability
quality review
feedback review
future analytics
```

---

## 15. File Storage Architecture

Uploaded files are stored under:

```text
UPLOAD_DIR=/app/data/raw
```

In Docker Compose, this is mounted from:

```text
./data/raw:/app/data/raw
```

The system stores:

```text
original file name in database
safe UUID-based file name on disk
source_url path in database
```

Delete protection:

```text
Before deleting a file, the backend validates that the path is inside UPLOAD_DIR.
```

This prevents unsafe arbitrary file deletion.

---

## 16. Docker Architecture

The local development stack uses Docker Compose.

Services:

```text
backend
postgres
```

### backend

Runs:

```text
FastAPI + Uvicorn
```

### postgres

Uses:

```text
pgvector/pgvector:pg16
```

This image provides PostgreSQL with pgvector support.

---

## 17. Configuration Architecture

Configuration is environment-based.

The backend uses Pydantic settings.

Important groups:

```text
application config
database config
upload config
JWT config
embedding config
LLM config
```

Example:

```env
APP_ENV=development
APP_PORT=8000
UPLOAD_DIR=/app/data/raw

DATABASE_URL=postgresql+psycopg2://insurance_user:insurance_password@postgres:5432/insurance_ai

EMBEDDING_PROVIDER=deterministic
EMBEDDING_DIMENSION=384

USE_LLM_ANSWER=false
LLM_PROVIDER=deterministic
```

---

## 18. Security Architecture

Implemented security controls:

```text
JWT authentication
employee/admin roles
admin-only document management
admin-only embedding rebuild
admin-only logs and feedback listing
employee-only active document visibility
safe DOCX file validation
safe file deletion under UPLOAD_DIR
password hashing
```

Not implemented yet:

```text
rate limiting
refresh tokens
password reset
Keycloak/OAuth
production secret management
account lockout
advanced audit logging
```

---

## 19. Current Request Flow Examples

### Employee asks a legal question

```text
Employee
  |
  v
POST /chat/ask
  |
  v
JWT validation
  |
  v
Hybrid retrieval from active legal chunks
  |
  v
Chat reranking
  |
  v
Answer generation
  |
  v
Question log saved
  |
  v
Answer + sources + question_log_id returned
```

### Admin uploads and processes a document

```text
Admin
  |
  v
POST /documents/upload
  |
  v
File validation + file save + document row
  |
  v
POST /documents/{id}/process
  |
  v
DOCX parsing + legal chunking
  |
  v
legal_chunks inserted
  |
  v
document status active
```

### Admin reviews answer quality

```text
Admin
  |
  v
GET /admin/logs
  |
  v
Select question log
  |
  v
GET /admin/logs/{log_id}
  |
  v
Review answer and used sources
  |
  v
GET /admin/feedback
```

---

## 20. Current Architecture Limitations

The current MVP architecture is strong enough for backend demonstration, but not production-ready.

Main limitations:

```text
no frontend yet
default embeddings are deterministic
external LLM disabled by default
no automatic Adilet integration
no OCR
no production deployment
no advanced analytics
no full legal quality benchmark
```

These are documented in:

```text
docs/limitations.md
```

---

## 21. Architecture Summary

The current system is a backend MVP for a legal RAG assistant.

It already supports:

```text
secure login
role-based access
document upload
document processing
legal chunk storage
keyword search
vector search
hybrid retrieval
chat with sources
feedback
admin logs
document lifecycle management
```

The architecture is intentionally modular, so future milestones can add:

```text
React frontend
production embedding model
external LLM activation
official legal source integration
analytics dashboard
production deployment
```