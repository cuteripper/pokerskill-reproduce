"""Validate the LLM integration path without a real API key (mock client)."""

import asyncio
import json
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pokerskill.engine import Hand, play_hand
from pokerskill import context_engine, skills, prompt_builder, action_grounding
from pokerskill.llm_client import OpenAICompatibleClient
from pokerskill.opponent import GTOApproxOpponent
from pokerskill.eval import run_hand


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeChoice:
    def __init__(self, content):
        self.message = FakeMessage(content)


class FakeResponse:
    def __init__(self, content):
        self.choices = [FakeChoice(content)]


class FakeCompletions:
    def __init__(self, response):
        self._r = response

    async def create(self, **kwargs):
        return self._r


class FakeChat:
    def __init__(self, response):
        self.completions = FakeCompletions(response)


class FakeClient:
    def __init__(self, response):
        self.chat = FakeChat(response)
        self.closed = False

    async def close(self):
        self.closed = True


def test_prompt_build_and_ground():
    hand = Hand(random.Random(1), hero_seat=0)
    hand.apply("b", 2.3)
    hand.apply("c", None)
    hand._advance_street()
    req = hand.decision_request()
    ctx = context_engine.analyze(hand, 0, equity_samples=60, rng=random.Random(1))
    fragments = skills.retrieve_skills(ctx, req["legal_actions"])
    system, user = prompt_builder.build_prompts(ctx, req)
    assert "P1" in system
    assert ("P2" in system) or ("P3" in system)
    assert "Legal actions" in user
    a, amt = action_grounding.ground_action({"action": "b", "amount": 5.0}, req)
    assert a == "b" and amt is not None
    a2, _ = action_grounding.ground_action({"action": "z"}, req)
    assert a2 in req["legal_actions"]
    print("OK prompt build + grounding")


async def test_llm_policy_end_to_end():
    def fake_response(state, is_hero):
        if "b" in state["legal_actions"]:
            return FakeResponse(json.dumps({"action": "b", "amount": 4.0, "reasoning": "value"}))
        return FakeResponse(json.dumps({"action": "c", "amount": None, "reasoning": "call"}))

    class MockLLM(OpenAICompatibleClient):
        async def decide(self, hand, use_skills=True, is_hero=True, max_retries=3):
            req = hand.decision_request()
            ctx = context_engine.analyze(hand, hand.to_act, equity_samples=40, rng=random.Random(0))
            system, user = prompt_builder.build_prompts(ctx, req) if use_skills else ("", "")
            resp = fake_response(req, is_hero)
            parsed = json.loads(resp.choices[0].message.content)
            return action_grounding.ground_action(parsed, req)

    policy = MockLLM()
    opp = GTOApproxOpponent(rng=random.Random(2))
    rng = random.Random(3)
    nets = []
    for i in range(60):
        net, _ = await run_hand(policy, opp, rng, hero_seat=i % 2, hand_id=i)
        nets.append(net)
    mean = sum(nets) / len(nets)
    print(f"OK LLM-path ran 60 hands end-to-end; mean net = {mean:+.2f} BB/hand")
    assert all(isinstance(n, (int, float)) for n in nets)


if __name__ == "__main__":
    test_prompt_build_and_ground()
    asyncio.run(test_llm_policy_end_to_end())
    print("ALL LLM-PATH TESTS PASSED")
