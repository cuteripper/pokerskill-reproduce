import os
import json
import asyncio
from typing import Optional


class LLMClient:
    def __init__(self, model: str, backend: str = "auto", api_key: str = "", base_url: str = ""):
        self.model = model
        self.backend = self._infer_backend(backend, model)
        self.api_key = api_key or self._get_api_key()
        self.base_url = base_url
        
        if not self.api_key:
            raise ValueError(f"API key not provided and no environment variable found for {self.backend}")

    def _infer_backend(self, backend: str, model: str) -> str:
        if backend and backend in ["claude", "openai"]:
            return backend
        model_lower = model.lower()
        if any(p in model_lower for p in ("claude", "opus", "sonnet", "haiku")):
            return "claude"
        return "openai"

    def _get_api_key(self) -> str:
        if self.backend == "claude":
            return os.environ.get("ANTHROPIC_API_KEY", "")
        else:
            return os.environ.get("OPENAI_API_KEY", "")

    async def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 1024) -> str:
        if self.backend == "claude":
            return await self._call_claude(prompt, temperature, max_tokens)
        else:
            return await self._call_openai(prompt, temperature, max_tokens)

    async def _call_claude(self, prompt: str, temperature: float, max_tokens: int) -> str:
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=self.api_key, base_url=self.base_url)
            response = await client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except ImportError:
            raise ImportError("anthropic package not installed. Install with: pip install anthropic")
        except Exception as e:
            raise RuntimeError(f"Claude API error: {str(e)}")

    async def _call_openai(self, prompt: str, temperature: float, max_tokens: int) -> str:
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        except ImportError:
            raise ImportError("openai package not installed. Install with: pip install openai")
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {str(e)}")

    @staticmethod
    def parse_response(response: str) -> dict:
        try:
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            return json.loads(response.strip())
        except json.JSONDecodeError:
            return {"action": "k", "reason": f"Failed to parse response: {response[:100]}"}

    @staticmethod
    def validate_action(action: str, legal_actions: list) -> bool:
        if action in legal_actions:
            return True
        if action.startswith("b"):
            return "b" in legal_actions
        return False