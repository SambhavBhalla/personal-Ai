from core.llm import LLMClient


class ConversationOrchestrator:
    def __init__(self, llm: LLMClient, system_prompt: str):
        self.llm = llm
        self.system_prompt = system_prompt

    def respond(self, history: list[dict[str, str]], message: str) -> str:
        messages = [{"role": "system", "content": self.system_prompt}, *history]
        messages.append({"role": "user", "content": message})
        return self.llm.generate(messages)
