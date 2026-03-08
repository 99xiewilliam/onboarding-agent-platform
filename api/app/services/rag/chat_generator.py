import json
from typing import Generator

import httpx

from app.core.config import get_settings


class ChatGenerator:
    def __init__(self) -> None:
        self.settings = get_settings()

    def stream_answer(self, system_prompt: str, user_prompt: str) -> Generator[str, None, None]:
        if not self.settings.openai_api_key:
            for part in self._fallback_answer(user_prompt):
                yield part
            return

        payload = {
            "model": self.settings.chat_model,
            "stream": True,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=120) as client:
            with client.stream("POST", f"{self.settings.openai_base_url}/chat/completions", json=payload, headers=headers) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        continue
                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                        token = obj["choices"][0]["delta"].get("content", "")
                    except Exception:
                        token = ""
                    if token:
                        yield token

    def _fallback_answer(self, user_prompt: str) -> Generator[str, None, None]:
        base = (
            "我已基于企业制度内容生成训练建议。"
            "当前为本地回退模式：请配置 OPENAI_API_KEY 以启用真实模型流式回答。"
            "\n\n" + user_prompt[:1200]
        )
        for token in base.split():
            yield token + " "
