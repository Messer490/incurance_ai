from __future__ import annotations

from typing import Protocol

import httpx

from app.config import get_settings


class LLMProvider(Protocol):
    provider_name: str
    model_name: str | None

    def generate_answer(
        self,
        *,
        question: str,
        sources: list[dict],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        ...


class DeterministicLLMProvider:
    provider_name = "deterministic"
    model_name = None

    def generate_answer(
        self,
        *,
        question: str,
        sources: list[dict],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        if not sources:
            return (
                "В загруженных и обработанных активных документах не найдены релевантные нормы "
                "по заданному вопросу.\n\n"
                "Ограничение:\n"
                "Ответ сформирован только на основе загруженных документов. "
                "Это не является официальным юридическим заключением."
            )

        lines = [
            "На основе загруженных документов найдены нормы, которые могут относиться к вопросу.",
            "",
            "Краткий вывод:",
            (
                "Ниже приведены только найденные фрагменты из загруженных источников. "
                "Для окончательного вывода требуется юридическая проверка."
            ),
            "",
            "Найденные нормы:",
        ]

        for index, source in enumerate(sources, start=1):
            source_title = self._format_source_title(source)
            preview = " ".join(str(source.get("preview") or "").split())
            lines.extend(
                [
                    f"{index}. {source_title}.",
                    f"   Фрагмент: {preview}",
                    "",
                ]
            )

        lines.extend(
            [
                "Ограничение:",
                (
                    "Ответ сформирован только на основе загруженных и обработанных документов. "
                    "Это не является официальным юридическим заключением."
                ),
            ]
        )
        return "\n".join(lines).strip()

    def _format_source_title(self, source: dict) -> str:
        parts = [str(source.get("document_title") or "Документ")]
        if source.get("article_number"):
            article = f"статья {source['article_number']}"
            if source.get("article_title"):
                article = f"{article}: {source['article_title']}"
            parts.append(article)
        elif source.get("article_title"):
            parts.append(str(source["article_title"]))

        return " - ".join(parts)


class OpenAICompatibleLLMProvider:
    def __init__(
        self,
        *,
        provider_name: str,
        model_name: str | None,
        api_key: str | None,
        base_url: str,
        timeout_seconds: float,
        temperature: float,
        max_tokens: int,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.provider_name = provider_name
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._http_client = http_client

    def generate_answer(
        self,
        *,
        question: str,
        sources: list[dict],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        if not self.api_key:
            raise RuntimeError(f"LLM provider {self.provider_name!r} requires LLM_API_KEY.")
        if not self.model_name:
            raise RuntimeError(f"LLM provider {self.provider_name!r} requires LLM_MODEL_NAME.")

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        client = self._http_client or httpx.Client(timeout=self.timeout_seconds)
        should_close_client = self._http_client is None
        try:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            message = self._extract_error_message(exc.response)
            raise RuntimeError(f"LLM provider {self.provider_name!r} request failed: {message}") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError(f"LLM provider {self.provider_name!r} request failed: {exc}") from exc
        finally:
            if should_close_client:
                client.close()

        answer = self._extract_answer(data)
        if not answer:
            raise RuntimeError(f"LLM provider {self.provider_name!r} returned an empty answer.")

        return answer

    def _extract_answer(self, data: dict) -> str:
        choices = data.get("choices")
        if not choices:
            raise RuntimeError(f"LLM provider {self.provider_name!r} response did not include choices.")

        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(
                item.get("text", "")
                for item in content
                if isinstance(item, dict)
            )
        if content is None:
            raise RuntimeError(f"LLM provider {self.provider_name!r} response did not include message content.")

        return str(content).strip()

    def _extract_error_message(self, response: httpx.Response) -> str:
        try:
            data = response.json()
        except ValueError:
            return response.text

        error = data.get("error")
        if isinstance(error, dict) and error.get("message"):
            return str(error["message"])

        return response.text


def create_llm_provider(
    *,
    provider_name: str,
    model_name: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout_seconds: float = 30.0,
    temperature: float = 0.0,
    max_tokens: int = 1500,
    http_client: httpx.Client | None = None,
) -> LLMProvider:
    normalized_provider = provider_name.strip().lower()
    if normalized_provider in {"deterministic", "local", "fake"}:
        return DeterministicLLMProvider()

    if normalized_provider == "openai":
        return OpenAICompatibleLLMProvider(
            provider_name="openai",
            model_name=model_name or None,
            api_key=api_key,
            base_url=base_url or "https://api.openai.com/v1",
            timeout_seconds=timeout_seconds,
            temperature=temperature,
            max_tokens=max_tokens,
            http_client=http_client,
        )

    if normalized_provider == "openrouter":
        return OpenAICompatibleLLMProvider(
            provider_name="openrouter",
            model_name=model_name or None,
            api_key=api_key,
            base_url=base_url or "https://openrouter.ai/api/v1",
            timeout_seconds=timeout_seconds,
            temperature=temperature,
            max_tokens=max_tokens,
            http_client=http_client,
        )

    if normalized_provider in {"azure_openai", "azure-openai"}:
        raise NotImplementedError(
            "Azure OpenAI provider needs deployment-specific endpoint configuration and is not implemented yet."
        )

    raise ValueError(f"Unsupported LLM provider: {provider_name}")


class LLMService:
    def __init__(self, provider: LLMProvider | None = None) -> None:
        if provider is not None:
            self._provider = provider
            self._provider_name = provider.provider_name
            self._model_name = provider.model_name
            return

        settings = get_settings()
        self._provider: LLMProvider | None = None
        self._configured_provider_name = settings.llm_provider
        self._configured_model_name = settings.llm_model_name or None
        self._configured_api_key = settings.llm_api_key or None
        self._configured_base_url = settings.llm_base_url or None
        self._configured_timeout_seconds = settings.llm_timeout_seconds
        self._configured_temperature = settings.llm_temperature
        self._configured_max_tokens = settings.llm_max_tokens
        self._provider_name = self._canonical_provider_name(settings.llm_provider)
        self._model_name = (
            self._configured_model_name
            if self._provider_name in {"openai", "openrouter"}
            else None
        )

    @property
    def provider(self) -> LLMProvider:
        if self._provider is None:
            self._provider = create_llm_provider(
                provider_name=self._configured_provider_name,
                model_name=self._configured_model_name,
                api_key=self._configured_api_key,
                base_url=self._configured_base_url,
                timeout_seconds=self._configured_timeout_seconds,
                temperature=self._configured_temperature,
                max_tokens=self._configured_max_tokens,
            )

        return self._provider

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def model_name(self) -> str | None:
        return self._model_name

    def generate_answer(
        self,
        *,
        question: str,
        sources: list[dict],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        return self.provider.generate_answer(
            question=question,
            sources=sources,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _canonical_provider_name(self, provider_name: str) -> str:
        normalized_provider = provider_name.strip().lower()
        if normalized_provider in {"deterministic", "local", "fake"}:
            return "deterministic"
        if normalized_provider in {"azure_openai", "azure-openai"}:
            return "azure_openai"
        if normalized_provider in {"openai", "openrouter"}:
            return normalized_provider

        return normalized_provider
