# Demo Script вЂ” Insurance AI Assistant

This document describes the recommended manual demo flow for the Insurance AI Assistant backend MVP.

The goal of the demo is to show that the system can:

- authenticate admin and employee users
- enforce role-based access control
- manage legal documents
- retrieve relevant legal chunks
- answer employee questions with sources
- collect feedback
- expose admin logs and feedback

---

## 1. Prerequisites

Before starting the demo, make sure Docker is running.

From the project root, start the stack:

```bash
docker compose up --build -d
```

Run database migrations:

```bash
docker compose exec backend alembic upgrade head
```

Create or update development users:

```bash
docker compose exec backend python scripts/create_dev_user.py
```

Run tests:

```bash
docker compose exec backend pytest
```

Expected result:

```text
81 passed
```

---

## 2. Development Accounts

The demo uses two local development accounts.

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

These accounts are only for local development and demo purposes.

---

## 3. Health Check

### Request

```http
GET /health
```

### Expected Response

```json
{
  "status": "ok",
  "service": "insurance-ai-assistant-backend"
}
```

### What this demonstrates

The FastAPI backend is running and reachable.

---

## 4. Login as Admin

### Request

```http
POST /auth/login
```

### Body

```json
{
  "email": "admin@example.com",
  "password": "admin123"
}
```

### Expected Response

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

### Postman Action

Save the returned token as:

```text
adminToken
```

### What this demonstrates

Admin authentication works and returns a JWT token.

---

## 5. Login as Employee

### Request

```http
POST /auth/login
```

### Body

```json
{
  "email": "employee@example.com",
  "password": "employee123"
}
```

### Expected Response

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "user": {
    "id": "...",
    "email": "employee@example.com",
    "full_name": "Employee User",
    "role": "employee",
    "is_active": true
  }
}
```

### Postman Action

Save the returned token as:

```text
employeeToken
```

### What this demonstrates

Employee authentication works and returns a JWT token.

---

## 6. Verify Current User

### Admin Request

```http
GET /auth/me
Authorization: Bearer <adminToken>
```

### Expected Admin Response

```json
{
  "email": "admin@example.com",
  "role": "admin",
  "is_active": true
}
```

### Employee Request

```http
GET /auth/me
Authorization: Bearer <employeeToken>
```

### Expected Employee Response

```json
{
  "email": "employee@example.com",
  "role": "employee",
  "is_active": true
}
```

### What this demonstrates

JWT verification works and the backend correctly identifies the current user.

---

## 7. Show Document List as Admin

### Request

```http
GET /documents
Authorization: Bearer <adminToken>
```

### Expected Result

Admin can see all documents, including:

- active documents
- uploaded documents
- failed documents
- archived documents

Example response item:

```json
{
  "id": "...",
  "title": "РћР“РџРћР’РўРЎ",
  "file_name": "РћР“РџРћР’РўРЎ.docx",
  "source_type": "uploaded_docx",
  "version_date": "2025-11-24",
  "status": "active",
  "chunks_count": 57
}
```

### What this demonstrates

Admins have full document visibility.

---

## 8. Show Document List as Employee

### Request

```http
GET /documents
Authorization: Bearer <employeeToken>
```

### Expected Result

Employee can see only active documents.

Uploaded, failed, or archived documents must not appear.

### What this demonstrates

Role-based document visibility works.

---

## 9. Show Document Detail

Use an active document ID, for example:

```text
2cc3fbfb-750d-43ca-9b82-d4060a0c91f2
```

### Admin Request

```http
GET /documents/{document_id}
Authorization: Bearer <adminToken>
```

### Expected Admin Result

Admin sees document metadata, including `source_url`.

```json
{
  "title": "РћР“РџРћР’РўРЎ",
  "status": "active",
  "source_url": "/app/data/raw/...",
  "chunks_count": 57
}
```

### Employee Request

```http
GET /documents/{document_id}
Authorization: Bearer <employeeToken>
```

### Expected Employee Result

Employee sees active document metadata, but `source_url` is hidden.

```json
{
  "title": "РћР“РџРћР’РўРЎ",
  "status": "active",
  "source_url": null,
  "chunks_count": 57
}
```

### What this demonstrates

Sensitive file path information is visible to admin but hidden from employee.

---

## 10. Show Legal Chunks

### Request

```http
GET /documents/{document_id}/chunks
Authorization: Bearer <employeeToken>
```

### Expected Result

For active documents, employee can view chunks.

Example chunk:

```json
{
  "chunk_index": 0,
  "article_number": "1",
  "article_title": "...",
  "text": "..."
}
```

### What this demonstrates

The system stores legal documents as searchable legal chunks.

---

## 11. Ask Legal Question as Employee

### Request

```http
POST /chat/ask
Authorization: Bearer <employeeToken>
Content-Type: application/json
```

### Body

```json
{
  "question": "РљРѕРіРґР° СЃС‚СЂР°С…РѕРІС‰РёРє РјРѕР¶РµС‚ РѕС‚РєР°Р·Р°С‚СЊ РІ РІС‹РїР»Р°С‚Рµ?",
  "limit": 5
}
```

### Expected Response

The response should include:

- `question_log_id`
- answer
- sources
- retrieval result count

Example structure:

```json
{
  "question_log_id": "...",
  "question": "РљРѕРіРґР° СЃС‚СЂР°С…РѕРІС‰РёРє РјРѕР¶РµС‚ РѕС‚РєР°Р·Р°С‚СЊ РІ РІС‹РїР»Р°С‚Рµ?",
  "answer": "...",
  "sources": [
    {
      "document_title": "Р“РљР Рљ Р“Р»Р°РІР° 40",
      "article_number": "839",
      "article_title": "РћСЃРЅРѕРІР°РЅРёСЏ РѕСЃРІРѕР±РѕР¶РґРµРЅРёСЏ СЃС‚СЂР°С…РѕРІС‰РёРєР° РѕС‚ РѕСЃСѓС‰РµСЃС‚РІР»РµРЅРёСЏ СЃС‚СЂР°С…РѕРІРѕР№ РІС‹РїР»Р°С‚С‹",
      "rank_position": 1,
      "chat_rank_score": 105.5286
    },
    {
      "document_title": "РћР“РџРћР’РўРЎ",
      "article_number": "29",
      "article_title": "РћСЃРЅРѕРІР°РЅРёСЏ РѕСЃРІРѕР±РѕР¶РґРµРЅРёСЏ СЃС‚СЂР°С…РѕРІС‰РёРєР° РѕС‚ РѕСЃСѓС‰РµСЃС‚РІР»РµРЅРёСЏ СЃС‚СЂР°С…РѕРІРѕР№ РІС‹РїР»Р°С‚С‹",
      "rank_position": 2,
      "chat_rank_score": 105.2312
    }
  ],
  "retrieval_results_count": 5
}
```

### What this demonstrates

The assistant can answer a legal question using retrieved legal sources.

---

## 12. Explain the Answer

During the demo, explain:

The answer is not generated freely from model memory.

The backend first retrieves relevant legal chunks from uploaded documents, then builds an answer from those sources.

The response includes source metadata:

- document title
- article number
- article title
- preview
- ranking score

This makes the answer traceable.

---

## 13. Submit Feedback

Use the `question_log_id` returned by `/chat/ask`.

### Request

```http
POST /feedback
Authorization: Bearer <employeeToken>
Content-Type: application/json
```

### Body

```json
{
  "question_log_id": "PASTE_QUESTION_LOG_ID_HERE",
  "rating": 5,
  "comment": "Answer was useful and sources were visible."
}
```

### Expected Response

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

### What this demonstrates

Users can rate answers and provide feedback.

---

## 14. Employee Cannot Access Admin Logs

### Request

```http
GET /admin/logs
Authorization: Bearer <employeeToken>
```

### Expected Response

```json
{
  "detail": "Insufficient permissions."
}
```

### What this demonstrates

Admin endpoints are protected from employees.

---

## 15. Admin Views Question Logs

### Request

```http
GET /admin/logs
Authorization: Bearer <adminToken>
```

### Expected Response

The response should show recent question logs.

Example item:

```json
{
  "id": "...",
  "user_id": "...",
  "question": "РљРѕРіРґР° СЃС‚СЂР°С…РѕРІС‰РёРє РјРѕР¶РµС‚ РѕС‚РєР°Р·Р°С‚СЊ РІ РІС‹РїР»Р°С‚Рµ?",
  "answer_preview": "...",
  "sources_count": 5,
  "feedback_count": 1,
  "created_at": "..."
}
```

### What this demonstrates

Admins can review employee questions, answer previews, source counts, and feedback counts.

---

## 16. Admin Views Question Log Detail

### Request

```http
GET /admin/logs/{log_id}
Authorization: Bearer <adminToken>
```

### Expected Response

The response should include:

- full question
- full answer
- used sources
- sources count
- feedback count
- created timestamp

### What this demonstrates

Admins can audit how answers were generated and which sources were used.

---

## 17. Admin Views Feedback

### Request

```http
GET /admin/feedback
Authorization: Bearer <adminToken>
```

### Expected Response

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

### What this demonstrates

Admins can review user feedback.

---

## 18. Admin Uploads Test Document

Use only a test/sample document.

Do not use important production documents during delete/archive demo.

### Request

```http
POST /documents/upload
Authorization: Bearer <adminToken>
Content-Type: multipart/form-data
```

### Form Data

```text
file: sample .docx file
title: TEST РћРЎ С‚СѓСЂРёСЃС‚Р°
version_date: 2025-11-24
```

### Expected Response

```json
{
  "id": "...",
  "title": "TEST РћРЎ С‚СѓСЂРёСЃС‚Р°",
  "file_name": "РћРЎ С‚СѓСЂРёСЃС‚Р°.docx",
  "status": "uploaded"
}
```

Save the returned document ID as:

```text
testDocId
```

### What this demonstrates

Admins can upload approved Word documents.

---

## 19. Employee Cannot Process Documents

### Request

```http
POST /documents/{testDocId}/process
Authorization: Bearer <employeeToken>
```

### Expected Response

```json
{
  "detail": "Insufficient permissions."
}
```

### What this demonstrates

Employees cannot perform document management operations.

---

## 20. Admin Processes Test Document

### Request

```http
POST /documents/{testDocId}/process
Authorization: Bearer <adminToken>
```

### Expected Response

```json
{
  "document_id": "...",
  "status": "active",
  "chunks_created": 31
}
```

### What this demonstrates

Admin can process an uploaded DOCX document into legal chunks.

---

## 21. Admin Archives Test Document

### Request

```http
POST /documents/{testDocId}/archive
Authorization: Bearer <adminToken>
```

### Expected Response

```json
{
  "id": "...",
  "status": "archived"
}
```

### What this demonstrates

Admin can remove a document from employee visibility without deleting it.

---

## 22. Employee Cannot View Archived Document

### Request

```http
GET /documents/{testDocId}
Authorization: Bearer <employeeToken>
```

### Expected Response

```json
{
  "detail": "Document is not available."
}
```

### What this demonstrates

Employees cannot access non-active documents.

---

## 23. Admin Deletes Test Document

### Request

```http
DELETE /documents/{testDocId}
Authorization: Bearer <adminToken>
```

### Expected Response

```json
{
  "id": "...",
  "deleted": true
}
```

### What this demonstrates

Admin can safely delete a test document and its related chunks.

---

## 24. Confirm Deleted Document Is Gone

### Request

```http
GET /documents/{testDocId}
Authorization: Bearer <adminToken>
```

### Expected Response

```json
{
  "detail": "Document not found."
}
```

### What this demonstrates

Document deletion was successful.

---

## 25. Optional: Process All Documents

Use this only if there are uploaded or failed test documents.

### Employee Request

```http
POST /documents/process-all
Authorization: Bearer <employeeToken>
```

### Expected Response

```json
{
  "detail": "Insufficient permissions."
}
```

### Admin Request

```http
POST /documents/process-all
Authorization: Bearer <adminToken>
```

### Expected Response

```json
{
  "processed": 1,
  "failed": 0,
  "results": [
    {
      "document_id": "...",
      "title": "...",
      "status": "active",
      "chunks_created": 31,
      "error": null
    }
  ]
}
```

### What this demonstrates

Admin can batch-process eligible documents.

---

## 26. Demo Talking Points

During the presentation, emphasize:

1. The system is source-grounded.
2. Employees cannot manage documents.
3. Admins control document lifecycle.
4. The assistant returns sources with each answer.
5. Feedback is linked to a concrete question log.
6. Admin logs support auditing and quality review.
7. The current system is a backend MVP.
8. The frontend is planned as a future milestone.

---

## 27. Known Demo Notes

- Postman should use Bearer Token authorization.
- Do not manually write the `Authorization` header if Postman Authorization tab is used.
- Login requests should use `No Auth`.
- Protected requests should use:
  - `{{adminToken}}` for admin requests
  - `{{employeeToken}}` for employee requests
- Do not send full JWT tokens in screenshots or reports.
- Use test documents for archive/delete demos.
- Do not delete the main legal documents used for chat/retrieval.

---

## 28. Expected Final Demo Result

At the end of the demo, the evaluator should see that:

```text
Backend starts successfully.
Users can login.
Roles are enforced.
Documents can be uploaded and processed.
Employees can ask legal questions.
Answers include sources.
Feedback can be submitted.
Admins can review logs and feedback.
Admins can manage documents.
Tests pass.
```

This confirms the backend MVP is working as an internal legal assistant foundation.
