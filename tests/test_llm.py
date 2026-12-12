import json
from unittest.mock import patch

from core.config import Settings
from core.llm import HTTPChatLLMClient


class FakeResponse:
    def __init__(self, content):
        self.content = json.dumps(content).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return self.content


def test_openai_compatible_provider_sends_configured_key_and_parses_reply():
    settings = Settings(
        llm_provider="openai",
        llm_base_url="https://example.invalid/v1",
        llm_api_key="test-key",
    )
    client = HTTPChatLLMClient(settings)

    with patch("core.llm.urlopen", return_value=FakeResponse(
        {"choices": [{"message": {"content": "Hello"}}]}
    )) as urlopen:
        assert client.generate([{"role": "user", "content": "Hi"}]) == "Hello"

    request = urlopen.call_args.args[0]
    assert request.full_url == "https://example.invalid/v1/chat/completions"
    assert request.get_header("Authorization").startswith("Bearer ")
    assert request.get_header("Authorization").endswith("test-key")


def test_ollama_provider_uses_chat_api():
    client = HTTPChatLLMClient(Settings(llm_provider="ollama"))

    with patch("core.llm.urlopen", return_value=FakeResponse(
        {"message": {"content": "Local reply"}}
    )) as urlopen:
        assert client.generate([{"role": "user", "content": "Hi"}]) == "Local reply"

    request = urlopen.call_args.args[0]
    assert request.full_url == "http://localhost:11434/api/chat"
