"""Rule-based 'PokerSkill Only' policy (no LLM).
"""

import random
from typing import Optional, Tuple

from . import context_engine
from . import skills


def _bet_size(req, ctx, kind: str) -> float:
    lo = req["raise_min"]
    hi = req["raise_max"]
    committed = req["to_act_in_pot"]
    pot = max(ctx.pot, 1.0)
    if kind == "open":
        target = 2.3
    elif kind == "3bet":
        target = 6.0
    elif kind == "value":
        target = committed + 0.66 * pot
    else:  # bluff
        target = committed + 0.75 * pot
    lo = lo if lo is not None else target
    hi = hi if hi is not None else target
    return max(lo, min(hi, target))


class RuleBasedPolicy:
    def __init__(self, rng: Optional[random.Random] = None, equity_samples: int = 100):
        self._rng = rng or random.Random(0)
        self.equity_samples = equity_samples

    def decide(self, hand, is_hero: bool = True) -> Tuple[str, Optional[float]]:
        acting_seat = hand.to_act
        req = hand.decision_request()
        ctx = context_engine.analyze(hand, acting_seat, equity_samples=self.equity_samples,
                                     rng=self._rng)
        skills.retrieve_skills(ctx, req["legal_actions"], req=req)
        rec = ctx.recommended_actions or req["legal_actions"]

        facing = ctx.facing_bet
        eq = ctx.equity
        tex = ctx.board_texture
        bluff_friendly = tex["monotone"] or tex["connected"] or tex["straight_possible"] or tex["top_rank"] >= 13
        r = self._rng.random()

        if ctx.street == "preflop":
            if "b" in rec:
                if (not facing and eq > 0.50) or (facing and eq > 0.72):
                    kind = "3bet" if facing else "open"
                    return "b", _bet_size(req, ctx, kind)
            if "c" in rec:
                return "c", None
            if "f" in rec:
                return "f", None
            return (rec[0] if rec else "k"), None

        if facing:
            if eq > 0.66 and "b" in rec:
                return "b", _bet_size(req, ctx, "value")
            if "c" in rec:
                return "c", None
            if "f" in rec:
                return "f", None
            if "c" in rec:
                return "c", None
            return (rec[0] if rec else "f"), None
        else:
            if eq > 0.60 and "b" in rec:
                return "b", _bet_size(req, ctx, "value")
            if eq < 0.40 and bluff_friendly and "b" in rec and r < 0.5:
                return "b", _bet_size(req, ctx, "bluff")
            if "k" in rec:
                return "k", None
            if "b" in rec and eq >= 0.40 and r < 0.3:
                return "b", _bet_size(req, ctx, "value")
            return (rec[0] if rec else "k"), None
