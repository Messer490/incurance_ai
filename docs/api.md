# API Reference

This document describes the current backend API for the Insurance AI Assistant MVP.

Base URL for local development:

```text
http://localhost:8000
```

---

## 1. Authentication Rules

The API uses JWT Bearer authentication.

Protected requests must include:

```http
Authorization: Bearer <access_token>
```

Development users can be created with:

```bash
docker compose exec backend python scripts/create_dev_user.py
```

Development accounts:

```text
admin@example.com / admin123
employee@example.com / employee123
```

---

## 2. Role Summary

### Public

Public endpoints do not require authentication.

```text
GET  /health
POST /auth/login
```

### Employee or Admin

These endpoints require a valid authenticated user.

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

### Admin Only

These endpoints require the `admin` role.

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

# Health

## GET /health

Returns backend health status.

### Authentication

Public.

### Response

```json
{
  "status": "ok",
  "service": "insurance-ai-assistant-backend"
}
```

---

# Auth

## POST /auth/login

Authenticates a user and returns a JWT access token.

### Authentication

Public.

### Request

```json
{
  "email": "admin@example.com",
  "password": "admin123"
}
```

### Response

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "user": {
    "id": "...",
    "email": "admin@example.com",
    "full_name": "Admin User",
    "role": "admin",
    "is_active": true
  }
}
```

### Error Responses

Invalid email or password:

```http
401 Unauthorized
```

```json
{
  "detail": "Invalid email or password."
}
```

Inactive user:

```http
403 Forbidden
```

```json
{
  "detail": "User account is inactive."
}
```

---

## GET /auth/me

Returns the currently authenticated user.

### Authentication

Employee or admin.

### Response

```json
{
  "id": "...",
  "email": "employee@example.com",
  "full_name": "Employee User",
  "role": "employee",
  "is_active": true
}
```

### Error Responses

Missing token:

```http
401 Unauthorized
```

Invalid token:

```http
401 Unauthorized
```

---

# Documents

## GET /documents

Lists documents visible to the current user.

### Authentication

Employee or admin.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `status` | string | no | Admin can filter by document status. Employee always sees active documents only. |
| `limit` | integer | no | Default `50`, minimum `1`, maximum `100`. |
| `offset` | integer | no | Default `0`, minimum `0`. |

### Behavior

Admin can see all documents.

Employee can see only documents with:

```text
status = active
```

### Response

```json
[
  {
    "id": "...",
    "title": "ОГПОВТС",
    "file_name": "ОГПОВТС.docx",
    "source_type": "uploaded_docx",
    "version_date": "2025-11-24",
    "status": "active",
    "uploaded_at": "...",
    "created_at": "...",
    "updated_at": "...",
    "chunks_count": 57
  }
]
```

---

## GET /documents/{document_id}

Returns document details.

### Authentication

Employee or admin.

### Behavior

Admin can view any document.

Employee can view only active documents.

Admin response includes `source_url`.

Employee response hides `source_url` by returning `null`.

### Response

```json
{
  "id": "...",
  "title": "ОГПОВТС",
  "file_name": "ОГПОВТС.docx",
  "source_type": "uploaded_docx",
  "source_url": "/app/data/raw/example.docx",
  "version_date": "2025-11-24",
  "status": "active",
  "uploaded_at": "...",
  "created_at": "...",
  "updated_at": "...",
  "chunks_count": 57
}
```

### Error Responses

Document not found:

```http
404 Not Found
```

```json
{
  "detail": "Document not found."
}
```

Employee tries to access non-active document:

```http
403 Forbidden
```

```json
{
  "detail": "Document is not available."
}
```

---

## POST /documents/upload

Uploads a `.docx` document.

### Authentication

Admin only.

### Request Type

```text
multipart/form-data
```

### Form Fields

| Field | Type | Required | Description |
|---|---:|---:|---|
| `file` | file | yes | `.docx` file |
| `title` | string | no | Document title. If missing, derived from file name. |
| `version_date` | date | no | Legal/source version date. |

### Response

```json
{
  "id": "...",
  "title": "ГКРК Глава 40",
  "file_name": "ГКРК Глава 40.docx",
  "source_type": "uploaded_docx",
  "version_date": "2025-11-24",
  "status": "uploaded",
  "uploaded_at": "..."
}
```

### Notes

The uploaded file is saved under `UPLOAD_DIR`.

The stored filename is UUID-based for safety.

The original filename is preserved in the database as metadata.

### Error Responses

Employee attempts upload:

```http
403 Forbidden
```

```json
{
  "detail": "Insufficient permissions."
}
```

Invalid file:

```http
400 Bad Request
```

---

## POST /documents/{document_id}/process

Processes one uploaded document into legal chunks.

### Authentication

Admin only.

### Response

```json
{
  "document_id": "...",
  "status": "active",
  "chunks_created": 54
}
```

### Behavior

The service:

1. loads the document file
2. extracts paragraphs
3. splits text into legal chunks
4. deletes old chunks for the document
5. inserts new chunks
6. sets document status to `active`

### Error Responses

Document not found:

```http
404 Not Found
```

Processing error:

```http
400 Bad Request
```

---

## POST /documents/process-all

Processes all eligible documents.

### Authentication

Admin only.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `force` | boolean | no | Default `false`. If `true`, also reprocesses active documents. |

### Behavior

With:

```text
force=false
```

Processes documents with status:

```text
uploaded
failed
```

With:

```text
force=true
```

Processes documents with status:

```text
uploaded
failed
active
```

Archived documents are not processed.

One failed document does not stop the rest.

### Response

```json
{
  "processed": 2,
  "failed": 0,
  "results": [
    {
      "document_id": "...",
      "title": "TEST ОС туриста",
      "status": "active",
      "chunks_created": 31,
      "error": null
    }
  ]
}
```

### Error Responses

Employee attempts process-all:

```http
403 Forbidden
```

```json
{
  "detail": "Insufficient permissions."
}
```

---

## POST /documents/{document_id}/archive

Archives a document.

### Authentication

Admin only.

### Behavior

Sets:

```text
status = archived
```

The file and chunks are not deleted.

Archived documents are not visible to employees.

### Response

```json
{
  "id": "...",
  "status": "archived"
}
```

### Error Responses

Document not found:

```http
404 Not Found
```

Employee attempts archive:

```http
403 Forbidden
```

---

## DELETE /documents/{document_id}

Deletes a document.

### Authentication

Admin only.

### Behavior

Deletes:

- document row
- related legal chunks
- stored file if it exists inside `UPLOAD_DIR`

The delete logic validates that the file is inside `UPLOAD_DIR` before deleting it.

### Response

```json
{
  "id": "...",
  "deleted": true
}
```

### Error Responses

Document not found:

```http
404 Not Found
```

Employee attempts delete:

```http
403 Forbidden
```

Unsafe file path:

```http
400 Bad Request
```

---

## GET /documents/{document_id}/chunks

Returns chunks for a document.

### Authentication

Employee or admin.

### Behavior

Admin can view chunks for any document.

Employee can view chunks only for active documents.

### Response

```json
[
  {
    "id": "...",
    "document_id": "...",
    "chunk_index": 0,
    "chapter_title": "Глава 40. Страхование",
    "article_number": "803",
    "article_title": "Договор страхования",
    "clause_number": null,
    "text": "...",
    "text_hash": "...",
    "chunk_metadata": {
      "chunk_type": "article"
    },
    "created_at": "..."
  }
]
```

---

# Search

## GET /search

Performs keyword search over active documents and legal chunks.

### Authentication

Employee or admin.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `query` | string | yes | Search query |
| `limit` | integer | no | Default `10`, minimum `1`, maximum `50` |
| `document_id` | UUID | no | Restrict search to one document |
| `article_number` | string | no | Restrict search to one article number |

### Example

```http
GET /search?query=страховой%20случай&limit=10
```

### Response

```json
[
  {
    "document_id": "...",
    "document_title": "ГКРК Глава 40",
    "chunk_id": "...",
    "chunk_index": 16,
    "chapter_title": "Глава 40. Страхование",
    "article_number": "817",
    "article_title": "Страховой интерес и страховой случай",
    "preview": "...",
    "score": 100
  }
]
```

---

# Embeddings

## POST /embeddings/rebuild

Rebuilds missing or all legal chunk embeddings.

### Authentication

Admin only.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `force` | boolean | no | Default `false`. If `true`, rebuilds all embeddings. |

### Examples

Rebuild missing embeddings:

```http
POST /embeddings/rebuild
```

Force rebuild all embeddings:

```http
POST /embeddings/rebuild?force=true
```

### Response

```json
{
  "chunks_processed": 111,
  "chunks_updated": 111,
  "force": true,
  "provider": "deterministic",
  "model_name": null
}
```

---

## GET /embeddings/search

Performs vector search over active legal chunks with embeddings.

### Authentication

Employee or admin.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `query` | string | yes | Search query |
| `limit` | integer | no | Default `10`, minimum `1`, maximum `50` |

### Example

```http
GET /embeddings/search?query=страховой%20случай&limit=5
```

### Response

```json
[
  {
    "document_id": "...",
    "document_title": "ГКРК Глава 40",
    "chunk_id": "...",
    "chunk_index": 45,
    "article_number": "839",
    "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
    "chapter_title": "Глава 40. Страхование",
    "preview": "...",
    "distance": 1.1976
  }
]
```

---

# Retrieval

## GET /retrieval/search

Performs hybrid retrieval using keyword and vector results.

### Authentication

Employee or admin.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `query` | string | yes | Retrieval query |
| `limit` | integer | no | Default `10`, minimum `1`, maximum `50` |
| `document_id` | UUID | no | Restrict retrieval to one document |
| `article_number` | string | no | Restrict retrieval to one article number |

### Response

```json
[
  {
    "document_id": "...",
    "document_title": "ГКРК Глава 40",
    "chunk_id": "...",
    "chunk_index": 45,
    "chapter_title": "Глава 40. Страхование",
    "article_number": "839",
    "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
    "preview": "...",
    "keyword_score": 60.0,
    "vector_score": 44.0,
    "final_score": 54.4,
    "matched_by": ["keyword", "vector"]
  }
]
```

---

# Chat

## POST /chat/ask

Asks a legal question and returns a source-grounded answer.

### Authentication

Employee or admin.

### Request

```json
{
  "question": "Когда страховщик может отказать в выплате?",
  "limit": 5
}
```

### Response

```json
{
  "question_log_id": "...",
  "question": "Когда страховщик может отказать в выплате?",
  "answer": "...",
  "sources": [
    {
      "document_id": "...",
      "document_title": "ГКРК Глава 40",
      "chunk_id": "...",
      "article_number": "839",
      "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
      "chapter_title": "Глава 40. Страхование",
      "preview": "...",
      "final_score": 15.5286,
      "chat_rank_score": 105.5286,
      "rank_position": 1,
      "matched_by": ["vector"]
    }
  ],
  "retrieval_results_count": 5
}
```

### Notes

The default answer is deterministic and source-grounded.

If `USE_LLM_ANSWER=true`, the answer can be generated through the configured LLM provider.

---

# Feedback

## POST /feedback

Creates feedback for a chat answer.

### Authentication

Employee or admin.

### Request

```json
{
  "question_log_id": "...",
  "rating": 5,
  "comment": "Answer was useful and sources were visible."
}
```

### Rules

Employee can submit feedback only for their own question logs.

Admin can submit feedback for any question log.

Rating must be between `1` and `5`.

### Response

```json
{
  "id": "...",
  "question_log_id": "...",
  "user_id": "...",
  "rating": 5,
  "comment": "Answer was useful and sources were visible.",
  "created_at": "..."
}
```

### Error Responses

Question log not found:

```http
404 Not Found
```

Employee submits feedback for another user's log:

```http
403 Forbidden
```

Invalid rating:

```http
422 Unprocessable Entity
```

---

# Admin

## GET /admin/logs

Lists question logs.

### Authentication

Admin only.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `limit` | integer | no | Default `50`, minimum `1`, maximum `100` |
| `offset` | integer | no | Default `0`, minimum `0` |
| `user_id` | UUID | no | Filter logs by user |

### Response

```json
[
  {
    "id": "...",
    "user_id": "...",
    "question": "Когда страховщик может отказать в выплате?",
    "answer_preview": "...",
    "sources_count": 5,
    "feedback_count": 1,
    "created_at": "..."
  }
]
```

### Error Responses

Employee attempts access:

```http
403 Forbidden
```

```json
{
  "detail": "Insufficient permissions."
}
```

---

## GET /admin/logs/{log_id}

Returns detailed question log information.

### Authentication

Admin only.

### Response

```json
{
  "id": "...",
  "user_id": "...",
  "question": "Когда страховщик может отказать в выплате?",
  "answer": "...",
  "used_sources": [
    {
      "document_title": "ГКРК Глава 40",
      "article_number": "839",
      "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
      "rank_position": 1
    }
  ],
  "sources_count": 5,
  "feedback_count": 1,
  "created_at": "..."
}
```

### Error Responses

Log not found:

```http
404 Not Found
```

```json
{
  "detail": "Question log not found."
}
```

Employee attempts access:

```http
403 Forbidden
```

---

## GET /admin/feedback

Lists submitted feedback.

### Authentication

Admin only.

### Query Parameters

| Parameter | Type | Required | Description |
|---|---:|---:|---|
| `limit` | integer | no | Default `50`, minimum `1`, maximum `100` |
| `offset` | integer | no | Default `0`, minimum `0` |
| `question_log_id` | UUID | no | Filter feedback by question log |

### Response

```json
[
  {
    "id": "...",
    "question_log_id": "...",
    "user_id": "...",
    "rating": 5,
    "comment": "Answer was useful and sources were visible.",
    "created_at": "..."
  }
]
```

---

# Common Error Responses

## 401 Unauthorized

Missing or invalid token.

```json
{
  "detail": "Not authenticated"
}
```

or:

```json
{
  "detail": "Could not validate credentials."
}
```

---

## 403 Forbidden

Authenticated user does not have permission.

```json
{
  "detail": "Insufficient permissions."
}
```

---

## 404 Not Found

Requested resource does not exist.

```json
{
  "detail": "Document not found."
}
```

or:

```json
{
  "detail": "Question log not found."
}
```

---

## 422 Unprocessable Entity

Request validation failed.

Example:

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "file"],
      "msg": "Field required"
    }
  ]
}
```

---

# Notes for Postman

Recommended environment variables:

```text
baseUrl=http://localhost:8000
adminEmail=admin@example.com
adminPassword=admin123
employeeEmail=employee@example.com
employeePassword=employee123
adminToken=
employeeToken=
docId=
testDocId=
questionLogId=
```

Login requests should use:

```text
Authorization: No Auth
```

Protected requests should use:

```text
Authorization tab
Auth Type: Bearer Token
Token: {{adminToken}} or {{employeeToken}}
```

Avoid manually adding the `Authorization` header if the Authorization tab is used.