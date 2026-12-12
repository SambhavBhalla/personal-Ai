import logging
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from api.models import (
    ConversationRequest,
    MessageResponse,
    ToolExecutionRequest,
    ToolExecutionResponse,
)
from core.config import Settings
from core.llm import LLMError, create_llm_client
from core.orchestrator import ConversationOrchestrator
from memory.sqlite_store import ConversationStore
from security.logging import configure_logging
from tools.builtin import create_builtin_tools
from tools.registry import ToolError, ToolRegistry

logger = logging.getLogger("nexus")


def create_app(
    settings: Settings | None = None,
    *,
    llm_client=None,
    store: ConversationStore | None = None,
    tool_registry: ToolRegistry | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging()
    application = FastAPI(title="NEXUS", version="1.0.0")
    application.state.settings = settings
    application.state.store = store or ConversationStore(settings.database_path)
    application.state.llm = llm_client or create_llm_client(settings)
    application.state.tools = tool_registry or create_builtin_tools(settings.workspace)
    application.state.orchestrator = ConversationOrchestrator(
        application.state.llm,
        "You are NEXUS, a helpful personal AI assistant. Be clear and concise.",
    )

    @application.exception_handler(LLMError)
    async def llm_error_handler(request: Request, exc: LLMError) -> JSONResponse:
        logger.exception("Language-model request failed", exc_info=exc)
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/api/tools")
    async def list_tools() -> list[dict[str, str]]:
        return application.state.tools.list_tools()

    @application.post("/api/tools/{name}", response_model=ToolExecutionResponse)
    async def execute_tool(name: str, body: ToolExecutionRequest) -> ToolExecutionResponse:
        try:
            result = application.state.tools.execute(name, body.arguments)
        except ToolError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return ToolExecutionResponse(name=name, result=result)

    @application.post("/api/conversations", response_model=MessageResponse)
    async def send_message(body: ConversationRequest) -> MessageResponse:
        conversation_id = body.conversation_id or str(uuid4())
        history = application.state.store.get_context(conversation_id)
        assistant_message = application.state.orchestrator.respond(history, body.message)
        application.state.store.add_message(conversation_id, "user", body.message)
        application.state.store.add_message(conversation_id, "assistant", assistant_message)
        return MessageResponse(
            conversation_id=conversation_id,
            user_message=body.message,
            assistant_message=assistant_message,
        )

    @application.get("/api/conversations/{conversation_id}")
    async def get_conversation(conversation_id: str) -> dict[str, object]:
        messages = application.state.store.get_messages(conversation_id)
        return {"conversation_id": conversation_id, "messages": messages}

    return application


app = create_app()
