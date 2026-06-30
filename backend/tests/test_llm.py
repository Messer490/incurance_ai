import pytest
import httpx
import json

from app.services.llm_service import (
    DeterministicLLMProvider,
    LLMService,
    OpenAICompatibleLLMProvider,
    create_llm_provider,
)
from app.services.prompt_builder import LegalPromptBuilder


def _sample_sources() -> list[dict]:
    return [
        {
            "document_id": "9227cc24-8e49-49db-88db-da93f3023f8b",
            "document_title": "ГКРК Глава 40",
            "chunk_id": "4f3c5f9f-e8f2-4464-8b95-5362fc633677",
            "article_number": "839",
            "article_title": "Основания освобождения страховщика от осуществления страховой выплаты",
            "chapter_title": "Глава 40. Страхование",
            "preview": "Страховщик вправе полностью или частично отказать страхователю в страховой выплате.",
            "final_score": 88.0,
            "chat_rank_score": 120.0,
            "rank_position": 1,
            "matched_by": ["keyword", "vector"],
        }
    ]


def test_prompt_builder_creates_source_grounded_prompts() -> None:
    prompt_builder = LegalPromptBuilder()

    bundle = prompt_builder.build(
        question="Когда страховщик может отказать в выплате?",
        sources=_sample_sources(),
    )

    assert "Отвечай только на основе предоставленных источников" in bundle.system_prompt
    assert "Не придумывай нормы" in bundle.system_prompt
    assert "Вопрос сотрудника: Когда страховщик может отказать в выплате?" in bundle.user_prompt
    assert "[Источник 1]" in bundle.user_prompt
    assert "ГКРК Глава 40" in bundle.user_prompt
    assert "статья 839" in bundle.user_prompt
    assert "Основания освобождения страховщика" in bundle.user_prompt


def test_prompt_builder_handles_empty_sources_safely() -> None:
    prompt_builder = LegalPromptBuilder()

    bundle = prompt_builder.build(question="Есть ли такая норма?", sources=[])

    assert "Источники не найдены." in bundle.user_prompt
    assert "Если источников недостаточно" in bundle.system_prompt


def test_deterministic_llm_provider_generates_answer_from_sources_only() -> None:
    provider = DeterministicLLMProvider()
    prompt_builder = LegalPromptBuilder()
    bundle = prompt_builder.build(
        question="Когда страховщик может отказать в выплате?",
        sources=_sample_sources(),
    )

    answer = provider.generate_answer(
        question="Когда страховщик может отказать в выплате?",
        sources=_sample_sources(),
        system_prompt=bundle.system_prompt,
        user_prompt=bundle.user_prompt,
    )

    assert "ГКРК Глава 40" in answer
    assert "статья 839" in answer
    assert "Страховщик вправе" in answer
    assert "не является официальным юридическим заключением" in answer


def test_llm_service_reports_deterministic_metadata() -> None:
    service = LLMService(provider=DeterministicLLMProvider())

    assert service.provider_name == "deterministic"
    assert service.model_name is None


def test_llm_provider_factory_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        create_llm_provider(provider_name="unknown", model_name=None)


def test_openai_compatible_provider_generates_answer_with_mocked_http_client() -> None:
    captured_request = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_request["url"] = str(request.url)
        captured_request["authorization"] = request.headers.get("authorization")
        captured_request["payload"] = request.read().decode("utf-8")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Ответ только на основе переданных источников.",
                        }
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleLLMProvider(
        provider_name="openai",
        model_name="gpt-test",
        api_key="test-key",
        base_url="https://api.example.test/v1",
        timeout_seconds=5.0,
        temperature=0.0,
        max_tokens=500,
        http_client=client,
    )

    answer = provider.generate_answer(
        question="question",
        sources=_sample_sources(),
        system_prompt="system rules",
        user_prompt="user prompt",
    )

    assert answer == "Ответ только на основе переданных источников."
    assert captured_request["url"] == "https://api.example.test/v1/chat/completions"
    assert captured_request["authorization"] == "Bearer test-key"
    payload = json.loads(captured_request["payload"])
    assert payload["model"] == "gpt-test"
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"


def test_openai_provider_factory_returns_external_provider_without_calling_network() -> None:
    provider = create_llm_provider(
        provider_name="openai",
        model_name="gpt-test",
        api_key="test-key",
    )

    assert provider.provider_name == "openai"
    assert provider.model_name == "gpt-test"


def test_openrouter_provider_factory_returns_external_provider_without_calling_network() -> None:
    provider = create_llm_provider(
        provider_name="openrouter",
        model_name="openai/gpt-test",
        api_key="test-key",
    )

    assert provider.provider_name == "openrouter"
    assert provider.model_name == "openai/gpt-test"


def test_external_llm_provider_requires_api_key() -> None:
    provider = create_llm_provider(provider_name="openai", model_name="gpt-test")

    with pytest.raises(RuntimeError, match="requires LLM_API_KEY"):
        provider.generate_answer(
            question="test",
            sources=[],
            system_prompt="system",
            user_prompt="user",
        )


def test_external_llm_provider_surfaces_http_errors_without_api_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "invalid api key"}})

    provider = create_llm_provider(
        provider_name="openai",
        model_name="gpt-test",
        api_key="secret-key",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(RuntimeError, match="invalid api key") as exc_info:
        provider.generate_answer(
            question="test",
            sources=[],
            system_prompt="system",
            user_prompt="user",
        )

    assert "secret-key" not in str(exc_info.value)


def test_azure_openai_provider_remains_explicitly_not_implemented() -> None:
    with pytest.raises(NotImplementedError, match="Azure OpenAI provider"):
        create_llm_provider(provider_name="azure_openai", model_name="deployment")
