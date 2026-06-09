import asyncio
from typing import AsyncGenerator
from ollama import AsyncClient

class llmOllama:
    def __init__(self, model_name: str = "qwen2.5:1.5b"):
        self.model_name = model_name

        self.client = AsyncClient(host="http://127.0.0.1:11434")
        
        self.system_prompt = (
            "You are a real-time voice assistant. "
            "Answer the user's question kindly and very concisely in one or two sentences only. "
            "Never use emoticons or symbols (*, -, # etc.) in your response. "
            "Use natural spoken language only."
        )

    async def generate_stream(self, text_input: str) -> AsyncGenerator[str, None]:
        if not text_input.strip():
            return

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": text_input}
        ]

        try:
            response_stream = await self.client.chat(
                model=self.model_name,
                messages=messages,
                stream=True
            )

            async for chunk in response_stream:
                if hasattr(chunk, 'message'):
                    token = chunk.message.content
                else:
                    token = chunk.get('message', {}).get('content', '')
                
                if token:
                    yield token

        except Exception as e:
            print(f"[llmOllama Error] 로컬 Ollama 엔진 통신 실패: {e}")
            yield "[대화 엔진에 오류가 발생했습니다.]"