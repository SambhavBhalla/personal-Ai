from fastapi.testclient import TestClient

from api.main import create_app
from core.config import Settings
from memory.sqlite_store import ConversationStore


def make_client(tmp_path):
    settings = Settings(database_path=tmp_path / "conversations.db", workspace=tmp_path)
    return TestClient(create_app(settings))


def test_health_tools_and_conversation_round_trip(tmp_path):
    client = make_client(tmp_path)

    assert client.get("/health").json() == {"status": "ok"}
    tool_names = {tool["name"] for tool in client.get("/api/tools").json()}
    assert {"calculator", "working_directory", "list_directory", "read_file"} <= tool_names

    first = client.post("/api/conversations", json={"message": "Hello"}).json()
    assert first["assistant_message"] == "Mock response: Hello"
    conversation_id = first["conversation_id"]
    second = client.post(
        "/api/conversations",
        json={"conversation_id": conversation_id, "message": "Again"},
    ).json()
    assert second["conversation_id"] == conversation_id
    assert [item["role"] for item in client.get(f"/api/conversations/{conversation_id}").json()["messages"]] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]


def test_tool_endpoint_calculates_and_rejects_unknown_tool(tmp_path):
    client = make_client(tmp_path)

    result = client.post("/api/tools/calculator", json={"arguments": {"expression": "2 + 3 * 4"}})
    assert result.status_code == 200
    assert result.json()["result"] == 14
    assert client.post("/api/tools/not-a-tool", json={"arguments": {}}).status_code == 400


def test_conversation_store_persists_across_instances(tmp_path):
    database_path = tmp_path / "messages.db"
    first = ConversationStore(database_path)
    first.add_message("conversation", "user", "Remember this")

    second = ConversationStore(database_path)
    assert second.get_context("conversation") == [{"role": "user", "content": "Remember this"}]
