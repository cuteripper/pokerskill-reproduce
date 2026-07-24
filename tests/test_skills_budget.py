"""Tests for the budget-integrated skill library and LLM client enhancements."""

import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pokerskill.engine import Hand
from pokerskill import context_engine, skills, prompt_builder, action_grounding
from pokerskill.llm_client import _infer_backend, llm_available


def _make_flop_ctx(req=None):
    """Build a Context on a flop spot where hero has top pair."""
    hand = Hand(random.Random(1), hero_seat=0)
    hand.apply("b", 2.3)
    hand.apply("c", None)
    hand._advance_street()
    req = req or hand.decision_request()
    ctx = context_engine.analyze(hand, 0, equity_samples=60, rng=random.Random(1))
    return ctx, req


def test_retrieve_skills_populates_budget_postflop():
    ctx, req = _make_flop_ctx()
    fragments = skills.retrieve_skills(ctx, req["legal_actions"], req=req)
    labels = [label for label, _ in fragments]
    assert "P1" in labels
    assert "P3" in labels
    assert "P4" in labels
    # postflop should compute a budget
    assert ctx.budget_info is not None
    assert "remaining_budget" in ctx.budget_info
    assert "viable_actions" in ctx.budget_info
    # recommended_actions must be a subset of legal actions
    for a in ctx.recommended_actions:
        assert a in req["legal_actions"]
    print("OK retrieve_skills populates budget postflop")


def test_retrieve_skills_preflop_has_no_budget():
    hand = Hand(random.Random(2), hero_seat=0)
    req = hand.decision_request()
    ctx = context_engine.analyze(hand, 0, equity_samples=40, rng=random.Random(2))
    skills.retrieve_skills(ctx, req["legal_actions"], req=req)
    assert ctx.budget_info is None  # preflop does not use the budget system
    assert ctx.recommended_actions  # still produces recommendations
    print("OK retrieve_skills preflop has no budget")


def test_retrieve_skills_backward_compat_without_req():
    """retrieve_skills must still work when req is None (backward compatible)."""
    ctx, req = _make_flop_ctx()
    # Passing only legal_actions (no req) should not crash and should skip budget.
    fragments = skills.retrieve_skills(ctx, req["legal_actions"])
    assert any(label == "P4" for label, _ in fragments)
    assert ctx.budget_info is None  # no req -> no budget computed
    print("OK retrieve_skills backward compat without req")


def test_budget_filters_disallowed_bet():
    """When attack budget is exhausted, 'b' should be filtered out of rec."""
    ctx, req = _make_flop_ctx()
    # Synthesize a budget_info that disallows betting.
    fake_budget = {
        "remaining_budget": {"attack": 0, "defense": 50},
        "viable_actions": {
            "b": {"allowed": False, "reason": "attack exhausted"},
            "c": {"allowed": True, "reason": "ok"},
            "k": {"allowed": True, "reason": "ok"},
            "f": {"allowed": True, "reason": "ok"},
        },
    }
    # Strong hand would normally recommend ['b'], but budget should filter it.
    ctx.equity = 0.9  # force STRONG branch
    frag, rec, sizing = skills.select_targeted_strategy(ctx, budget_info=fake_budget)
    assert "b" not in rec, f"bet should be filtered, got {rec}"
    assert len(rec) >= 1  # always at least one action
    print(f"OK budget filters disallowed bet (rec={rec})")


def test_budget_keeps_bet_when_allowed():
    ctx, req = _make_flop_ctx()
    fake_budget = {
        "remaining_budget": {"attack": 80, "defense": 80},
        "viable_actions": {
            "b": {"allowed": True, "reason": "ok"},
            "c": {"allowed": True, "reason": "ok"},
        },
    }
    ctx.equity = 0.9
    frag, rec, sizing = skills.select_targeted_strategy(ctx, budget_info=fake_budget)
    assert "b" in rec
    assert "Budget:" in frag  # fragment enriched with budget summary
    print(f"OK budget keeps allowed bet (rec={rec})")


def test_prompt_builder_includes_budget():
    ctx, req = _make_flop_ctx()
    system, user = prompt_builder.build_prompts(ctx, req)
    assert "[P1]" in system
    assert "[P4]" in system
    # Budget line should appear in the user prompt when budget is computed.
    assert "Budget:" in user
    print("OK prompt_builder includes budget")


def test_action_grounding_clamps_bet():
    hand = Hand(random.Random(3), hero_seat=0)
    hand.apply("b", 2.3)
    req = hand.decision_request()
    # Bet above raise_max should be clamped down.
    action, amount = action_grounding.ground_action(
        {"action": "b", "amount": 9999.0}, req
    )
    assert action == "b"
    assert amount <= req["raise_max"] + 1e-6
    # Bet below raise_min should be clamped up.
    action, amount = action_grounding.ground_action(
        {"action": "b", "amount": 0.1}, req
    )
    assert action == "b"
    assert amount >= req["raise_min"] - 1e-6
    print("OK action_grounding clamps bet")


def test_action_grounding_illegal_fallback():
    hand = Hand(random.Random(4), hero_seat=0)
    hand.apply("b", 2.3)
    req = hand.decision_request()
    # Garbage action should fall back to a legal action.
    action, amount = action_grounding.ground_action({"action": "zzz"}, req)
    assert action in req["legal_actions"]
    print(f"OK action_grounding illegal fallback -> {action}")


def test_infer_backend():
    assert _infer_backend("claude-3-opus") == "claude"
    assert _infer_backend("claude-3-5-sonnet-20241022") == "claude"
    assert _infer_backend("claude-3-haiku") == "claude"
    assert _infer_backend("gpt-4o") == "openai"
    assert _infer_backend("deepseek-chat") == "openai"
    assert _infer_backend("") == "openai"
    print("OK infer_backend")


def test_engine_zero_sum_with_budget_policy():
    """A full hand with the rule-based (budget-aware) policy must conserve chips."""
    from pokerskill.policy_rulebased import RuleBasedPolicy
    from pokerskill.opponent import GTOApproxOpponent
    from pokerskill.engine import play_hand
    rng = random.Random(99)
    hero = RuleBasedPolicy(equity_samples=40)
    vill = GTOApproxOpponent(rng=random.Random(7), equity_samples=40)
    worst = 0.0
    for i in range(50):
        _, hand = play_hand(hero, vill, rng, hero_seat=i % 2, hand_id=i)
        s = hand.net_for_seat(0) + hand.net_for_seat(1)
        worst = max(worst, abs(s))
    assert worst < 1e-6, f"zero-sum violated with budget policy: {worst}"
    print(f"OK zero-sum with budget policy (max|sum|={worst:.2e})")


if __name__ == "__main__":
    test_retrieve_skills_populates_budget_postflop()
    test_retrieve_skills_preflop_has_no_budget()
    test_retrieve_skills_backward_compat_without_req()
    test_budget_filters_disallowed_bet()
    test_budget_keeps_bet_when_allowed()
    test_prompt_builder_includes_budget()
    test_action_grounding_clamps_bet()
    test_action_grounding_illegal_fallback()
    test_infer_backend()
    test_engine_zero_sum_with_budget_policy()
    print("ALL SKILLS/BUDGET TESTS PASSED")
