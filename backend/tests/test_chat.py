from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import routes_chat
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.models.question_log import QuestionLog
from app.models.user import User
from app.services.embedding_service import EmbeddingService


class LLMEnabledSettings:
    use_llm_answer = True


@pytest.fixture(autouse=True)
def chat_auth_override():
    db = SessionLocal()
    user = User(
        email=f"chat-auth-{uuid4().hex}@example.com",
        hashed_password="unused",
        role="employee",
        is_active=True,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        app.dependency_overrides[routes_chat.get_current_user] = lambda: SimpleNamespace(
            id=user.id,
            role=user.role,
            is_active=True,
        )
        yield user
    finally:
        app.dependency_overrides.pop(routes_chat.get_current_user, None)
        db.query(QuestionLog).filter(QuestionLog.user_id == user.id).delete()
        db.query(User).filter(User.id == user.id).delete()
        db.commit()
        db.close()


@pytest.fixture
def chat_records():
    embedding_service = EmbeddingService()
    db = SessionLocal()
    document = Document(
        title="Chat Test Law",
        file_name="chat-test.docx",
        source_type="uploaded_docx",
        status="active",
    )
    try:
        db.add(document)
        db.flush()
        chunk = LegalChunk(
            document_id=document.id,
            chunk_index=0,
            chapter_title="Глава 1. Выплаты",
            article_number="900",
            article_title="Отказ в страховой выплате",
            text="Страховщик вправе отказать в страховой выплате в случаях, предусмотренных законом.",
            text_hash="chat-900",
            chunk_metadata={"source": "test"},
            embedding=embedding_service.embed_text("Когда страховщик может отказать в выплате?"),
        )
        db.add(chunk)
        db.commit()
        db.refresh(document)
        db.refresh(chunk)

        yield {"document_id": document.id, "chunk_id": chunk.id}
    finally:
        db.query(QuestionLog).filter(QuestionLog.question.like("CHAT_TEST_%")).delete(
            synchronize_session=False
        )
        db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
        db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_chat_ask_returns_answer_and_sources_when_retrieval_finds_chunks(chat_records) -> None:
    client = TestClient(app)

    response = client.post(
        "/chat/ask",
        json={"question": "CHAT_TEST_Когда страховщик может отказать в выплате?", "limit": 5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "CHAT_TEST_Когда страховщик может отказать в выплате?"
    assert "На основе загруженных документов" in body["answer"]
    assert "Ограничение:" in body["answer"]
    assert body["sources"]
    assert body["retrieval_results_count"] >= 1
    assert any(source["chunk_id"] == str(chat_records["chunk_id"]) for source in body["sources"])
    assert body["sources"][0]["rank_position"] == 1
    assert "chat_rank_score" in body["sources"][0]
    assert "final_score" in body["sources"][0]


def test_chat_ask_returns_safe_no_results_answer_when_retrieval_finds_nothing(monkeypatch) -> None:
    class EmptyRetrievalService:
        def search(self, db, *, query: str, limit: int, document_id=None, article_number=None):
            return []

    monkeypatch.setattr(routes_chat, "chat_retrieval_service", EmptyRetrievalService())
    client = TestClient(app)

    response = client.post(
        "/chat/ask",
        json={"question": "CHAT_TEST_zzzzzzzzzz_no_keyword_match_zzzzzzzzzz", "limit": 5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["sources"] == []
    assert body["retrieval_results_count"] == 0
    assert "не найдены релевантные нормы" in body["answer"]
    assert "не является официальным юридическим заключением" in body["answer"]


def test_chat_ask_empty_question_returns_400() -> None:
    client = TestClient(app)

    response = client.post("/chat/ask", json={"question": "   ", "limit": 5})

    assert response.status_code == 400


def test_chat_ask_limit_validation_works() -> None:
    client = TestClient(app)

    response = client.post("/chat/ask", json={"question": "CHAT_TEST_limit", "limit": 11})

    assert response.status_code == 422


def test_chat_ask_creates_question_log(chat_records) -> None:
    client = TestClient(app)
    question = "CHAT_TEST_log Когда страховщик может отказать?"

    response = client.post("/chat/ask", json={"question": question, "limit": 5})

    assert response.status_code == 200
    db = SessionLocal()
    try:
        log = db.query(QuestionLog).filter(QuestionLog.question == question).one_or_none()
        assert log is not None
        assert log.answer is not None
        assert log.used_sources is not None
        assert "rank_position" in log.used_sources[0]
        assert "chat_rank_score" in log.used_sources[0]
    finally:
        db.close()


def test_chat_ask_uses_llm_service_when_config_flag_enabled(monkeypatch, chat_records) -> None:
    class RecordingLLMService:
        def __init__(self) -> None:
            self.calls = []

        def generate_answer(self, *, question: str, sources: list[dict], system_prompt: str, user_prompt: str) -> str:
            self.calls.append(
                {
                    "question": question,
                    "sources": sources,
                    "system_prompt": system_prompt,
                    "user_prompt": user_prompt,
                }
            )
            return "CHAT_TEST_LLM_ANSWER"

    llm_service = RecordingLLMService()
    monkeypatch.setattr(routes_chat, "get_settings", lambda: LLMEnabledSettings())
    monkeypatch.setattr(routes_chat, "llm_service", llm_service)

    client = TestClient(app)
    question = "CHAT_TEST_llm РљРѕРіРґР° СЃС‚СЂР°С…РѕРІС‰РёРє РјРѕР¶РµС‚ РѕС‚РєР°Р·Р°С‚СЊ?"

    response = client.post("/chat/ask", json={"question": question, "limit": 5})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "CHAT_TEST_LLM_ANSWER"
    assert body["sources"]
    assert len(llm_service.calls) == 1
    assert llm_service.calls[0]["question"] == question
    assert llm_service.calls[0]["sources"][0]["rank_position"] == 1
    assert "Вопрос сотрудника" in llm_service.calls[0]["user_prompt"]
    assert "Документ:" in llm_service.calls[0]["user_prompt"]
    assert "Фрагмент:" in llm_service.calls[0]["user_prompt"]

    db = SessionLocal()
    try:
        log = db.query(QuestionLog).filter(QuestionLog.question == question).one_or_none()
        assert log is not None
        assert log.answer == "CHAT_TEST_LLM_ANSWER"
    finally:
        db.close()


def test_chat_ask_returns_500_when_llm_generation_fails(monkeypatch, chat_records) -> None:
    class FailingLLMService:
        def generate_answer(self, *, question: str, sources: list[dict], system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("provider unavailable")

    monkeypatch.setattr(routes_chat, "get_settings", lambda: LLMEnabledSettings())
    monkeypatch.setattr(routes_chat, "llm_service", FailingLLMService())

    client = TestClient(app)
    response = client.post(
        "/chat/ask",
        json={"question": "CHAT_TEST_llm_error РљРѕРіРґР° СЃС‚СЂР°С…РѕРІС‰РёРє?", "limit": 5},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "LLM answer generation failed: provider unavailable"
