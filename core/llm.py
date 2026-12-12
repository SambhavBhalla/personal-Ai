import json
from abc import ABC, abstractmethod
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.config import Settings


class LLMError(RuntimeError):
    """Raised when a configured language-model provider cannot respond."""


class LLMClient(ABC):
    @abstractmethod
    def generate(self, messages: list[dict[str, str]]) -> str:
        """Return the assistant response for a sequence of chat messages."""


class MockLLMClient(LLMClient):
    def generate(self, messages: list[dict[str, str]]) -> str:
        latest_user_message = next(
            (message["content"] for message in reversed(messages) if message["role"] == "user"),
            "",
        )
        return f"Mock response: {latest_user_message}"


class HTTPChatLLMClient(LLMClient):
    def __init__(self, settings: Settings):
        self.settings = settings

    def generate(self, messages: list[dict[str, str]]) -> str:
        model = self.settings.provider_model()

        if self.settings.llm_provider == "ollama":
            url = f"{self.settings.provider_base_url()}/api/chat"
            payload = {"model": model, "messages": messages, "stream": False}
        else:
            url = f"{self.settings.provider_base_url()}/chat/completions"
            payload = {"model": model, "messages": messages, "stream": False}

        headers = {"Content-Type": "application/json"}
        if self.settings.llm_provider == "openai" and self.settings.llm_api_key:
            headers["Authorization"] = "Bearer " + self.settings.llm_api_key

        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.settings.request_timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            raise LLMError("The configured language-model provider could not respond.") from exc

        try:
            if self.settings.llm_provider == "ollama":
                content = body["message"]["content"]
            else:
                content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("The language-model provider returned an invalid response.") from exc
        if not isinstance(content, str):
            raise LLMError("The language-model provider returned an invalid response.")
        return content


def create_llm_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "mock":
        return MockLLMClient()
    return HTTPChatLLMClient(settings)
