"""LLM client (async) supporting OpenAI-compatible APIs and Anthropic Claude.

Reads config from environment:
  OPENAI_API_KEY / ANTHROPIC_API_KEY - required to use the LLM path
  OPENAI_BASE_URL  - OpenAI API base (also used for OpenRouter / proxies)
  OPENAI_MODEL     - model name (auto-detects Claude models by name)

The client auto-detects the backend from the model name: any model containing
'claude', 'opus', 'sonnet', or 'haiku' is routed to the Anthropic Messages API;
everything else goes through the OpenAI Chat Completions API.
"""

import os
import json
import random
from typing import Optional, Tuple

from . import context_engine
from . import prompt_builder
from . import action_grounding


def llm_available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY"))


def _infer_backend(model: str) -> str:
    model_lower = (model or "").lower()
    if any(p in model_lower for p in ("claude", "opus", "sonnet", "haiku")):
        return "claude"
    return "openai"


class OpenAICompatibleClient:
    def __init__(self, model: Optional[str] = None, base_url: Optional[str] = None,
                 api_key: Optional[str] = None, temperature: float = 0.3,
                 max_tokens: int = 1024, equity_samples: int = 100):
        self.model = model or os.environ.get("OPENAI_MODEL") or "gpt-4o"
        self.backend = _infer_backend(self.model)
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL") or None
        # Pick the right API key for the detected backend.
        if api_key:
            self.api_key = api_key
        elif self.backend == "claude":
            self.api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
        else:
            self.api_key = os.environ.get("OPENAI_API_KEY") or ""
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.equity_samples = equity_samples
        self._rng = random.Random(0)
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            if self.backend == "claude":
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(
                    api_key=self.api_key,
                    **({"base_url": self.base_url} if self.base_url else {}),
                )
            else:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    **({"base_url": self.base_url} if self.base_url else {}),
                )
        return self._client

    async def _call_llm(self, system: str, user: str) -> str:
        """Dispatch to the backend-specific chat API and return raw text content."""
        client = self._ensure_client()
        if self.backend == "claude":
            resp = await client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return resp.content[0].text if resp.content else ""
        # OpenAI-compatible
        resp = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content or ""

    async def decide(self, hand, use_skills: bool = True, is_hero: bool = True,
                     max_retries: int = 3) -> Tuple[str, Optional[float]]:
        acting_seat = hand.to_act
        req = hand.decision_request()
        ctx = context_engine.analyze(hand, acting_seat, equity_samples=self.equity_samples,
                                     rng=self._rng)
        if use_skills:
            system, user = prompt_builder.build_prompts(ctx, req)
        else:
            system = (
                "You are an expert heads-up No-Limit Texas Hold'em player. Output strict JSON: "
                '{"action": "f"|"k"|"c"|"b", "amount": <number|null>, "reasoning": "..."}. '
                "Choose only from the legal actions. For 'b', amount is total bet size in BB "
                "within [raise_min, raise_max]."
            )
            user = (
                f"Street: {req['street']} | You are: {req['hero_position']} | To act: {req['to_act_position']}\n"
                f"Pot: {req['pot']:.2f} BB | Your stack: {req['hero_stack']:.1f} | Opp stack: {req['villain_stack']:.1f}\n"
                f"Your hole cards: {req['hero_hole_cards']}\n"
                f"Board: {req['board_cards'] or '(none)'}\n"
                f"Legal actions: {', '.join(req['legal_actions'])}\n"
            )
            if "b" in req["legal_actions"]:
                user += f"raise_min: {req['raise_min']:.2f} BB, raise_max: {req['raise_max']:.2f} BB\n"
            # Claude baseline needs an explicit JSON instruction in the user turn.
            if self.backend == "claude":
                user += '\nRespond with strict JSON: {"action": "f"|"k"|"c"|"b", "amount": <number|null>, "reasoning": "..."}'

        last_err = None
        for attempt in range(max_retries + 1):
            try:
                content = await self._call_llm(system, user)
                parsed = json.loads(content)
                return action_grounding.ground_action(parsed, req)
            except Exception as e:
                last_err = e
                if attempt < max_retries:
                    continue
        legal = req["legal_actions"]
        fallback = "k" if "k" in legal else ("c" if "c" in legal else legal[0])
        return fallback, None

    async def close(self):
        if self._client is not None:
            try:
                await self._client.close()
            except Exception:
                pass
