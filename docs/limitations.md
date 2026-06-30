# Limitations

This document describes the current limitations of the Insurance AI Assistant backend MVP.

The purpose of this file is to make the project scope clear and avoid overclaiming what the system can currently do.

---

## 1. Current Project Scope

The current system is a backend MVP.

It includes:

- FastAPI backend
- PostgreSQL database
- pgvector support
- document upload
- DOCX parsing
- legal chunking
- keyword search
- vector search foundation
- hybrid retrieval
- source-grounded chat response
- JWT authentication
- employee/admin roles
- document management
- feedback
- admin logs

It does not include a production frontend yet.

---

## 2. Not an Official Legal Authority

The system does not provide official legal advice.

It is an internal assistant that helps employees search and understand uploaded legal documents.

All important legal decisions must be reviewed by qualified legal professionals.

The assistant should be treated as a support tool, not as a final legal decision-maker.

---

## 3. Depends on Uploaded Documents

The assistant can answer only from documents that have been:

1. uploaded
2. processed
3. split into legal chunks
4. stored in the database
5. made active

If a law, amendment, regulation, or legal interpretation is missing from the uploaded documents, the system may not know about it.

If uploaded documents are outdated, the answer may also be outdated.

---

## 4. No Automatic Adilet Integration Yet

The current MVP does not automatically fetch laws from Adilet or any official external legal database.

Documents must be uploaded manually by an admin.

Future improvement:

```text
Automatic integration with official legal sources.
Version tracking for updated laws.
Scheduled document refresh.
```

---

## 5. No Legal Version Control Workflow Yet

The database has fields such as `version_date`, but the system does not yet implement a full legal version-control workflow.

Current limitations:

- no automatic comparison between law versions
- no amendment tracking
- no automatic detection of outdated documents
- no official source verification
- no legal approval workflow before activation

Future improvement:

```text
Add document version history.
Add active/superseded legal document states.
Add source verification metadata.
Add legal reviewer approval before documents become active.
```

---

## 6. DOCX Only

The current upload pipeline supports `.docx` files.

Not supported yet:

- PDF
- scanned PDF
- images
- HTML pages
- Excel files
- email attachments
- OCR-based extraction

Future improvement:

```text
Add PDF parsing.
Add OCR for scanned legal documents.
Add source-specific importers.
```

---

## 7. No OCR

The system cannot read scanned documents or image-based legal files.

If a legal document is scanned as an image, the current parser will not extract text from it.

Future improvement:

```text
Add OCR pipeline for scanned PDFs and images.
Validate OCR quality before using extracted text in legal answers.
```

---

## 8. Chunking Is Rule-Based

Legal chunking currently uses deterministic rules to split documents by legal article/chapter patterns.

This works for documents with clear legal structure, such as:

```text
РЎС‚Р°С‚СЊСЏ 803. Р”РѕРіРѕРІРѕСЂ СЃС‚СЂР°С…РѕРІР°РЅРёСЏ
Р“Р»Р°РІР° 40. РЎС‚СЂР°С…РѕРІР°РЅРёРµ
```

Limitations:

- unusual formatting may reduce chunk quality
- tables may not be handled well
- nested clauses/subclauses may not always be perfectly represented
- footnotes and amendments may not always be structurally separated

Future improvement:

```text
Improve clause-level parsing.
Support subclauses.
Support tables.
Add document-specific chunking diagnostics.
```

---

## 9. Deterministic Embeddings Are Default

The default embedding provider is deterministic and development-oriented.

It is stable and testable, but it is not a production-quality semantic embedding model.

This means semantic retrieval may be weaker than expected for complex legal questions.

Future improvement:

```text
Enable a production multilingual embedding model.
Rebuild all embeddings using the real provider.
Evaluate retrieval quality on a benchmark question set.
```

---

## 10. External LLM Is Optional and Disabled by Default

The project includes an OpenAI-compatible external LLM provider abstraction.

However, by default:

```env
USE_LLM_ANSWER=false
LLM_PROVIDER=deterministic
```

The current default answer is deterministic and source-grounded.

External LLM support can be enabled later by setting provider configuration and API key values.

Limitations:

- no external LLM is required for local development
- no API key is included in the repository
- real LLM answer quality has not yet been evaluated
- external LLM cost, latency, and privacy risks must be considered

Future improvement:

```text
Enable external LLM only after retrieval quality is strong.
Add strict prompt evaluation.
Add hallucination checks.
Add fallback behavior when the provider fails.
```

---

## 11. No Frontend Yet

The current project is a working backend and frontend MVP.

The system can be tested through:

- Postman
- curl
- automated tests

A React + TypeScript frontend is implemented and verified with automated tests.

Future frontend should include:

```text
Login page.
Employee chat page.
Source cards.
Document list.
Admin upload panel.
Admin logs page.
Feedback UI.
```

---

## 12. No Production User Management Yet

Current users are created through a development script:

```bash
docker compose exec backend python scripts/create_dev_user.py
```

Development accounts:

```text
admin@example.com / admin123
employee@example.com / employee123
```

These are not production credentials.

Not implemented yet:

- real user registration
- password reset
- email verification
- account management UI
- audit trail for admin user actions
- Keycloak/OAuth integration

Future improvement:

```text
Integrate with company identity provider.
Use Keycloak or OAuth.
Add proper user administration.
```

---

## 13. JWT Secret Must Be Changed in Production

The project uses JWT authentication.

The development secret is suitable only for local testing.

In production:

```text
JWT_SECRET_KEY must be strong, private, and stored securely.
```

Do not commit production secrets to Git.

---

## 14. No Production Deployment Yet

The current deployment setup is Docker Compose for local development.

Not implemented yet:

- production container registry
- CI/CD pipeline
- HTTPS configuration
- reverse proxy
- production monitoring
- centralized logging
- backup/restore process
- scaling strategy

Future improvement:

```text
Add production deployment configuration.
Add CI/CD.
Add monitoring and alerting.
Add database backup strategy.
```

---

## 15. No Advanced Analytics Yet

The system stores question logs and feedback, but advanced analytics are not implemented.

Not available yet:

- dashboard metrics
- answer quality trends
- retrieval precision/recall evaluation
- low-confidence answer detection
- most asked legal topics
- per-document usage analytics

Future improvement:

```text
Add admin analytics dashboard.
Track retrieval quality.
Track feedback trends.
Identify weak document coverage areas.
```

---

## 16. No Automated Legal Quality Evaluation Yet

The system has tests for backend behavior, but it does not yet include a legal QA benchmark.

Current tests verify:

- endpoints
- authentication
- authorization
- parsing behavior
- retrieval mechanics
- response structures

They do not fully prove legal answer correctness.

Future improvement:

```text
Create benchmark legal questions.
Define expected source articles.
Measure retrieval accuracy.
Measure answer faithfulness.
Review results with legal experts.
```

---

## 17. No Fine-Tuning

The system does not fine-tune an LLM.

This is intentional.

The safer MVP approach is retrieval-augmented generation using uploaded legal sources.

Future fine-tuning should only be considered if there is:

```text
a clear dataset,
a quality evaluation method,
legal review,
privacy approval,
and measurable benefit over RAG.
```

---

## 18. Privacy and Data Protection

The system may process internal legal documents and employee questions.

Current MVP limitations:

- no advanced privacy dashboard
- no data retention policy
- no anonymization pipeline
- no production audit log for all admin actions

Future improvement:

```text
Define data retention rules.
Add admin activity audit logs.
Add privacy review.
Add secure production logging.
```

---

## 19. Security Limitations

Implemented security:

- JWT authentication
- employee/admin roles
- admin-only document management
- restricted employee visibility
- file extension and DOCX header validation
- safe delete path validation for uploaded files

Not implemented yet:

- rate limiting
- brute-force login protection
- refresh tokens
- account lockout
- password policy
- CSRF protection for browser-based frontend
- security headers
- production secret management

Future improvement:

```text
Add rate limiting.
Add refresh token strategy.
Add stronger password policy.
Add production-grade secret management.
```

---

## 20. Current Test Coverage Limitation

The current test suite passes, but some later manual QA features may not yet have dedicated automated tests.

Current observed test result:

```text
81 passed
```

Before final production-style submission, it would be better to add tests for:

```text
admin logs
feedback endpoints
document management edge cases
safe delete behavior
process-all behavior
```

---

## 21. Demo Limitation

The demo uses development accounts and manually uploaded sample documents.

This is suitable for academic/project demonstration, but not for production.

Do not present the MVP as a finished enterprise legal platform.

Present it as:

```text
a working backend foundation for an internal legal RAG assistant.
```

---

## 22. Summary

The current MVP is useful for demonstrating the backend architecture and core legal RAG workflow.

It already supports:

```text
authentication
role-based access
document upload
document processing
search
retrieval
chat with sources
feedback
admin logs
document management
```

However, it still needs frontend, production embeddings, stronger evaluation, production security, and official legal-source integration before real organizational deployment.
