# Verification Plan

This document describes how to verify the current Insurance AI Assistant MVP.

The goal of verification is to prove that the backend and frontend can be started, tested, and manually demonstrated with authentication, document management, retrieval, chat, feedback, admin logs, and role-based access control.

---

## 1. Verification Scope

The current verification covers:

```text
backend startup
frontend startup
database connectivity
database migrations
development users
authentication
authorization
document upload
document processing
document management
search
embeddings
retrieval
chat
chat reranking
feedback
admin logs
safe delete
process-all
frontend route protection
frontend chat flow
frontend admin flow
```

The project is no longer backend-only. The React + TypeScript frontend is implemented and included in verification.

---

## 2. Prerequisites

Before running verification, make sure:

```text
Docker Desktop is running
project files are saved
.env or docker-compose defaults are configured
Node.js and npm are installed
browser is available for frontend manual QA
Postman is available for optional API checks
```

The project should be run from the project root:

```bash
insurance-ai-assistant/
```

---

## 3. Start Services

Run:

```bash
docker compose up --build -d
```

Expected result:

```text
backend container is running
postgres container is running
postgres service is healthy
```

Check containers:

```bash
docker compose ps
```

Expected services:

```text
insurance-ai-assistant-backend
insurance-ai-assistant-postgres
```

---

## 4. Run Database Migrations

Run:

```bash
docker compose exec backend alembic upgrade head
```

Expected result:

```text
No migration errors.
Database schema is up to date.
```

Optional migration check:

```bash
docker compose exec backend alembic check
```

Expected result:

```text
No new upgrade operations detected.
```

---

## 5. Create Development Users

Run:

```bash
docker compose exec backend python scripts/create_dev_user.py
```

Expected result:

```text
created or updated: admin@example.com (admin)
created or updated: employee@example.com (employee)
Development users are ready.
```

Development accounts:

```text
admin@example.com / admin123
employee@example.com / employee123
```

These accounts are only for local development.

---

## 6. Run Backend Automated Tests

Run backend tests with deterministic embeddings:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

Expected current result:

```text
81 passed
```

Warnings from `python-jose` may appear:

```text
DeprecationWarning: datetime.datetime.utcnow() is deprecated
```

These warnings come from the dependency and do not currently break the project.

---

## 7. Run Frontend Automated Tests

From the frontend folder:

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

## 8. Health Check Verification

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

### Pass Criteria

```text
Response status is 200.
Response body contains status = ok.
```

---

## 9. Authentication Verification

### Admin Login

Request:

```http
POST /auth/login
```

Body:

```json
{
  "email": "admin@example.com",
  "password": "admin123"
}
```

Expected response:

```text
200 OK
access_token exists
user.role = admin
```

### Employee Login

Request:

```http
POST /auth/login
```

Body:

```json
{
  "email": "employee@example.com",
  "password": "employee123"
}
```

Expected response:

```text
200 OK
access_token exists
user.role = employee
```

### Current User Check

Admin:

```http
GET /auth/me
Authorization: Bearer <adminToken>
```

Expected:

```text
200 OK
email = admin@example.com
role = admin
```

Employee:

```http
GET /auth/me
Authorization: Bearer <employeeToken>
```

Expected:

```text
200 OK
email = employee@example.com
role = employee
```

### Pass Criteria

```text
Both users can login.
Both users receive JWT tokens.
Both users can call /auth/me.
Invalid or missing token returns 401.
```

---

## 10. Authorization Verification

Verify that employees cannot access admin-only operations.

Employee should receive:

```json
{
  "detail": "Insufficient permissions."
}
```

for these endpoints:

```text
POST   /documents/upload
POST   /documents/{document_id}/process
POST   /documents/process-all
POST   /documents/{document_id}/archive
DELETE /documents/{document_id}
POST   /embeddings/rebuild
GET    /admin/logs
GET    /admin/logs/{log_id}
GET    /admin/feedback
```

### Pass Criteria

```text
Employee receives 403 for admin-only endpoints.
Admin can access admin-only endpoints.
```

---

## 11. Document Management Verification

Verify these document behaviors:

```text
Admin can list all documents.
Employee can list only active documents.
Admin can inspect document details including source_url.
Employee can inspect only active documents and source_url is hidden.
Admin can upload .docx documents.
Employee cannot upload documents.
Admin can process one document.
Admin can process all eligible documents.
Admin can archive documents.
Admin can delete test documents.
Employee cannot process, archive, or delete documents.
```

Do not delete the main legal documents used for retrieval demo:

```text
ОГПОВТС
ГКРК Глава 40
ОС экологии
```

### Pass Criteria

```text
Document permissions are role-safe.
Only active documents are visible to employees.
Document processing creates legal chunks.
Safe delete removes test documents and related chunks.
```

---

## 12. Search And Retrieval Verification

### Keyword Search

```http
GET /search?query=страховой%20случай&limit=10
Authorization: Bearer <employeeToken>
```

Expected:

```text
200 OK
list of keyword search results
results include document and article metadata
```

### Vector Search

```http
GET /embeddings/search?query=страховой%20случай&limit=5
Authorization: Bearer <employeeToken>
```

Expected:

```text
200 OK
results include vector distance
results come from active documents
```

### Hybrid Retrieval

```http
GET /retrieval/search?query=страховой%20случай&limit=10
Authorization: Bearer <employeeToken>
```

Expected result fields:

```text
document_id
document_title
chunk_id
article_number
article_title
preview
keyword_score
vector_score
final_score
matched_by
```

### Pass Criteria

```text
Search returns relevant active chunks.
Vector search returns distance values.
Hybrid retrieval combines keyword and vector signals.
Duplicate chunks are merged.
Ranking fields are visible.
```

---

## 13. Embedding Rebuild Verification

### Employee Request

```http
POST /embeddings/rebuild
Authorization: Bearer <employeeToken>
```

Expected:

```json
{
  "detail": "Insufficient permissions."
}
```

### Admin Request

```http
POST /embeddings/rebuild
Authorization: Bearer <adminToken>
```

Expected when embeddings already exist:

```json
{
  "chunks_processed": 0,
  "chunks_updated": 0,
  "force": false
}
```

### Force Rebuild

```http
POST /embeddings/rebuild?force=true
Authorization: Bearer <adminToken>
```

Expected:

```text
chunks_processed > 0
chunks_updated > 0
```

### Pass Criteria

```text
Only admin can rebuild embeddings.
Force rebuild updates all chunks.
```

---

## 14. Milestone 20 Retrieval Ranking Verification

Milestone 20 verifies that chat retrieval is not only vector-based, but also uses legal-specific reranking.

### Retrieval Ranking Behavior

For the question:

```text
Когда страховщик может отказать в выплате?
```

Expected high-priority sources:

```text
Article 839 — ГКРК Глава 40
Article 29 — ОГПОВТС
```

The final chat sources should not contain duplicate entries for the same `document_id + article_number`.

### Ranking Logic To Verify

The chat retrieval layer should apply:

```text
larger candidate pool
query expansion
legal refusal/payment intent boost
query-term overlap boost
article-level source deduplication
```

### Automated Regression Tests

Run:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest tests/test_chat_retrieval.py -q
```

Expected:

```text
6 passed
```

Run full backend tests:

```bash
docker compose exec -e EMBEDDING_PROVIDER=deterministic backend pytest
```

Expected:

```text
81 passed
```

---

## 15. Chat Verification

### Request

```http
POST /chat/ask
Authorization: Bearer <employeeToken>
Content-Type: application/json
```

Body:

```json
{
  "question": "Когда страховщик может отказать в выплате?",
  "limit": 5
}
```

Expected response contains:

```text
question_log_id
question
answer
sources
retrieval_results_count
```

Expected top sources for this question:

```text
ГКРК Глава 40 — статья 839
ОГПОВТС — статья 29
```

### Pass Criteria

```text
Chat returns an answer.
Answer includes sources.
question_log_id is returned.
Sources include rank_position and chat_rank_score.
Article 839 appears near the top.
Article 29 appears near the top.
Duplicate Article 839 entries are not shown.
```

---

## 16. Feedback Verification

Use the `question_log_id` from `/chat/ask`.

### Request

```http
POST /feedback
Authorization: Bearer <employeeToken>
Content-Type: application/json
```

Body:

```json
{
  "question_log_id": "PASTE_QUESTION_LOG_ID_HERE",
  "rating": 5,
  "comment": "Answer was useful and sources were visible."
}
```

Expected response:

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

### Invalid Rating Check

Rating below 1 or above 5 should return:

```text
422 Unprocessable Entity
```

### Pass Criteria

```text
Employee can submit feedback for own question log.
Feedback is linked to question_log_id.
Invalid ratings are rejected.
```

---

## 17. Admin Logs And Feedback Verification

### Employee Requests

Employee should receive:

```json
{
  "detail": "Insufficient permissions."
}
```

for:

```text
GET /admin/logs
GET /admin/logs/{log_id}
GET /admin/feedback
```

### Admin Requests

Admin can access:

```text
GET /admin/logs
GET /admin/logs/{log_id}
GET /admin/feedback
```

Expected admin log fields:

```text
id
user_id
question
answer
answer_preview
used_sources
sources_count
feedback_count
created_at
```

Expected admin feedback fields:

```text
id
question_log_id
user_id
rating
comment
created_at
```

### Pass Criteria

```text
Employee cannot access admin logs or feedback list.
Admin can list logs.
Admin can inspect full answers and used sources.
Admin can view feedback.
Feedback can be filtered by question_log_id.
```

---

## 18. Frontend Manual Verification

Start frontend:

```bash
cd frontend
npm run dev
```

Open:

```text
http://localhost:5173
```

Manual pass checklist:

```text
1. Login as employee.
2. Employee sees only Chat and Documents.
3. Employee opens /documents and sees only active documents.
4. Employee opens /chat.
5. Employee asks: Когда страховщик может отказать в выплате?
6. Answer appears.
7. Source cards appear.
8. Article 839 appears near the top.
9. Article 29 appears near the top.
10. Feedback submit works.
11. Open /admin/documents manually as employee.
12. Employee gets Access denied.
13. Logout.
14. Login as admin.
15. Admin sees Chat, Documents, Admin Documents, Admin Logs.
16. Admin opens /admin/documents.
17. Admin can see document registry.
18. Admin opens /admin/logs.
19. Logs are visible.
20. Log detail opens.
21. Answer is visible.
22. Readable used sources are visible.
23. Raw used sources JSON is available.
24. Feedback registry is visible.
```

---

## 19. Postman Verification Notes

Recommended Postman environment variables:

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

Do not manually add the `Authorization` header if the Authorization tab is used.

Do not share full JWT tokens in screenshots or reports.

---

## 20. Encoding Note

PowerShell may display Cyrillic JSON output incorrectly in raw terminal output.

This does not indicate backend data corruption.

The frontend should render Russian text normally.

---

## 21. Final Verification Result

The MVP can be considered verified when:

```text
backend automated tests pass
frontend automated tests pass
frontend production build passes
manual browser QA passes
role restrictions are confirmed
document management flow works
RAG chat flow works
retrieval ranking shows Article 839 and Article 29 for the refusal/payment question
feedback/admin logs work
test documents can be safely cleaned up
```

The project should not be presented as a production legal system yet.

It should be presented as:

```text
a working local MVP for an internal source-grounded legal assistant.
```
