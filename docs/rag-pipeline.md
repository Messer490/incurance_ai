# RAG Pipeline

This document explains the current Retrieval-Augmented Generation pipeline used by the Insurance AI Assistant backend MVP.

The system is designed to answer employee questions using only uploaded and processed legal documents.

---

## 1. Pipeline Overview

High-level flow:

```text
DOCX legal documents
        |
        v
Admin upload
        |
        v
File validation
        |
        v
DOCX parsing
        |
        v
Legal chunking
        |
        v
PostgreSQL storage
        |
        v
Embedding generation
        |
        v
pgvector storage
        |
        v
Keyword search
        |
        v
Vector search
        |
        v
Hybrid retrieval
        |
        v
Chat reranking
        |
        v
Source-grounded answer
        |
        v
Feedback and admin logs
```

The key principle is:

```text
The assistant must answer only from retrieved uploaded legal sources.
```

---

## 2. Document Upload Stage

Endpoint:

```http
POST /documents/upload
```

Role:

```text
admin only
```

The admin uploads a Word document containing legal text.

The upload service validates:

```text
file name
file extension
content type
DOCX header
empty file cases
unsafe path cases
```

Only `.docx` files are accepted.

The uploaded file is saved under:

```text
/app/data/raw
```

In Docker Compose, this path is mounted from:

```text
./data/raw
```

The physical file is saved with a UUID-based safe filename.

The original filename is stored in the database.

---

## 3. Document Metadata Storage

After upload, the backend creates a row in the `documents` table.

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

After upload, document status is:

```text
uploaded
```

At this point, the document is stored but not yet searchable by chat.

It must be processed first.

---

## 4. DOCX Parsing Stage

Endpoint:

```http
POST /documents/{document_id}/process
```

Role:

```text
admin only
```

The processing service loads the uploaded file from `source_url`.

The parser uses:

```text
python-docx
```

The parser extracts readable paragraphs from the document.

Empty paragraphs are ignored.

Whitespace is normalized.

Example input paragraphs:

```text
Глава 40. Страхование
Статья 803. Договор страхования
По договору страхования одна сторона обязуется...
```

The result is a clean list of paragraphs.

---

## 5. Legal Chunking Stage

The legal chunker splits extracted text into legal chunks.

It detects legal structures such as:

```text
Глава 40. Страхование
Статья 803. Договор страхования
Статья 809-1. Накопительное страхование
```

For each chunk, the system stores metadata such as:

```text
chapter_title
article_number
article_title
clause_number
chunk_type
part
total_parts
```

Example chunk metadata:

```json
{
  "chunk_type": "article",
  "part": 1,
  "total_parts": 1
}
```

Large articles may be split into multiple parts.

Example:

```text
article_part
part: 1
total_parts: 2
```

If no article headings are detected, the system falls back to paragraph-based chunking.

---

## 6. Legal Chunk Storage

Chunks are stored in the `legal_chunks` table.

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

The `document_id` links each chunk to its source document.

The `text` field stores the legal text used for retrieval and answer generation.

The `text_hash` helps identify duplicate or repeated text.

The `embedding` field stores the vector representation used by pgvector.

---

## 7. Repeatable Processing

Document processing is repeatable.

When a document is processed again:

```text
old chunks are deleted
new chunks are inserted
document status is updated
```

This allows the admin to reprocess a document after improving chunking logic or replacing the uploaded file.

Processing success sets the document status to:

```text
active
```

Processing failure sets the document status to:

```text
failed
```

---

## 8. Document Visibility After Processing

Only documents with status:

```text
active
```

are visible to employees and searchable by retrieval endpoints.

Employees cannot see:

```text
uploaded
processing
failed
archived
```

Admins can see all documents.

This prevents employees from receiving answers from unprocessed or inactive documents.

---

## 9. Embedding Generation Stage

Endpoint:

```http
POST /embeddings/rebuild
```

Role:

```text
admin only
```

The embedding service converts chunk text into vectors.

Current default provider:

```text
deterministic
```

This provider is stable for tests and local development, but it is not a production-quality semantic embedding model.

The architecture supports future real multilingual embedding providers.

Embedding configuration:

```env
EMBEDDING_PROVIDER=deterministic
EMBEDDING_MODEL_NAME=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSION=384
```

---

## 10. Embedding Storage

Embeddings are stored in:

```text
legal_chunks.embedding
```

The column uses pgvector:

```text
Vector(384)
```

The database image is:

```text
pgvector/pgvector:pg16
```

The vector extension is enabled through migration.

---

## 11. Rebuild Modes

### Rebuild Missing Embeddings

```http
POST /embeddings/rebuild
```

This processes only chunks where:

```text
embedding IS NULL
```

### Force Rebuild All Embeddings

```http
POST /embeddings/rebuild?force=true
```

This rebuilds embeddings for all chunks.

Use this after:

```text
changing embedding provider
changing embedding model
changing embedding logic
reprocessing many documents
```

---

## 12. Keyword Search

Endpoint:

```http
GET /search
```

Role:

```text
employee or admin
```

Keyword search works over active documents only.

It searches:

```text
legal_chunks.text
legal_chunks.article_title
legal_chunks.article_number
documents.title
documents.file_name
```

Basic ranking:

```text
100 = exact article number match
80  = article title match
60  = chunk text match
40  = document title/file name match
```

Example:

```http
GET /search?query=817
```

This can return an exact article match.

---

## 13. Vector Search

Endpoint:

```http
GET /embeddings/search
```

Role:

```text
employee or admin
```

Vector search:

```text
embeds the user query
searches legal_chunks.embedding with pgvector
orders results by vector distance
returns nearest chunks
```

Only active documents with non-null embeddings are searched.

Example:

```http
GET /embeddings/search?query=страховой%20случай&limit=5
```

Response includes:

```text
document_id
document_title
chunk_id
article_number
article_title
chapter_title
preview
distance
```

---

## 14. Hybrid Retrieval

Endpoint:

```http
GET /retrieval/search
```

Role:

```text
employee or admin
```

Hybrid retrieval combines:

```text
keyword search
vector search
duplicate merging
hybrid score calculation
```

A result can be matched by:

```text
keyword
vector
keyword + vector
```

Each result includes:

```text
keyword_score
vector_score
final_score
matched_by
```

The purpose of hybrid retrieval is to improve recall and robustness.

Keyword search helps with exact legal terms and article numbers.

Vector search helps with semantic similarity.

---

## 15. Chat-Specific Retrieval

Endpoint:

```http
POST /chat/ask
```

The chat endpoint uses a chat-specific retrieval layer.

Flow:

```text
question
  |
  v
hybrid retrieval
  |
  v
chat reranking
  |
  v
top legal sources
```

The chat reranker boosts results when important legal terms appear in:

```text
article_title
preview
legal refusal/payment phrases
```

Example question:

```text
Когда страховщик может отказать в выплате?
```

Expected high-ranked sources:

```text
ГКРК Глава 40 — статья 839
ОГПОВТС — статья 29
```

These articles are directly related to refusal of insurance payment.

---

## 16. Source Ranking Transparency

Each chat source includes:

```text
final_score
chat_rank_score
rank_position
matched_by
```

Meaning:

```text
final_score       = original hybrid retrieval score
chat_rank_score   = score after chat-specific reranking
rank_position     = final order shown to user
matched_by        = whether source came from keyword/vector retrieval
```

This helps debug why a source appears in the answer.

---

## 17. Answer Generation

The default answer generation is deterministic.

It uses:

```text
retrieved legal sources
```

and creates a draft answer that includes:

```text
short conclusion
found legal norms
source snippets
limitation statement
```

The answer does not claim to be an official legal opinion.

Default behavior:

```env
USE_LLM_ANSWER=false
```

This means the backend uses the local deterministic answer service.

---

## 18. Optional LLM Generation

The project includes an LLM provider abstraction.

Supported architecture:

```text
LLMService
  |
  +-- deterministic provider
  |
  +-- OpenAI-compatible provider
  |
  +-- OpenRouter-compatible provider
```

External LLM mode can be enabled later:

```env
USE_LLM_ANSWER=true
LLM_PROVIDER=openai
LLM_MODEL_NAME=<model-name>
LLM_API_KEY=<secret-key>
```

The LLM prompt is built with strict source-grounding rules.

Even with an external LLM, the answer should be based only on retrieved sources.

---

## 19. Chat Logging

Every successful chat request creates a row in:

```text
question_logs
```

Stored data:

```text
user_id
question
answer
used_sources
created_at
```

The `/chat/ask` response includes:

```text
question_log_id
```

This allows feedback to be linked to a specific answer.

---

## 20. Feedback Stage

Endpoint:

```http
POST /feedback
```

Role:

```text
employee or admin
```

A user can submit feedback for a generated answer.

Request:

```json
{
  "question_log_id": "...",
  "rating": 5,
  "comment": "Answer was useful and sources were visible."
}
```

Rules:

```text
employee can submit feedback only for their own question logs
admin can submit feedback for any question log
rating must be from 1 to 5
```

Feedback is stored in:

```text
feedback
```

---

## 21. Admin Review Stage

Admins can inspect logs and feedback.

Endpoints:

```http
GET /admin/logs
GET /admin/logs/{log_id}
GET /admin/feedback
```

Admin logs show:

```text
question
answer preview
sources_count
feedback_count
created_at
```

Admin log detail shows:

```text
full question
full answer
used sources
sources_count
feedback_count
created_at
```

This supports auditability and quality review.

---

## 22. End-to-End Example

Example employee question:

```text
Когда страховщик может отказать в выплате?
```

Expected RAG flow:

```text
1. User sends question to /chat/ask.
2. Backend validates JWT token.
3. Backend searches active legal chunks.
4. Hybrid retrieval finds relevant sources.
5. Chat reranker prioritizes refusal/payment articles.
6. Answer service creates source-grounded answer.
7. Question log is saved.
8. Response returns answer, sources, and question_log_id.
9. User submits feedback.
10. Admin reviews the question log and feedback.
```

Expected top sources:

```text
ГКРК Глава 40 — статья 839
ОГПОВТС — статья 29
```

---

## 23. Why RAG Is Used

RAG is used because legal answers must be grounded in explicit sources.

The goal is not to let an LLM answer freely from memory.

The goal is:

```text
retrieve relevant legal norms
show the source
answer based on retrieved legal text
allow audit and feedback
```

This is safer for legal/internal company use than a generic chatbot.

---

## 24. Current RAG Limitations

Current limitations:

```text
default embeddings are deterministic
retrieval quality is not yet benchmarked
no automatic legal source updates
no Adilet integration
no OCR
no frontend
no production legal review workflow
external LLM disabled by default
```

The current system is suitable as a backend MVP and demo foundation.

It is not yet a production legal decision-making system.

---

## 25. Future Improvements

Recommended next improvements:

```text
production multilingual embeddings
retrieval quality benchmark
frontend UI
source card visualization
admin analytics
automatic legal source integration
OCR support
legal version tracking
answer faithfulness evaluation
production deployment
```

---

## 26. Summary

The current RAG pipeline supports:

```text
document upload
DOCX parsing
legal chunking
PostgreSQL storage
pgvector embeddings
keyword search
vector search
hybrid retrieval
chat reranking
source-grounded answers
feedback
admin logs
```

This provides a working backend foundation for an internal insurance legal assistant.