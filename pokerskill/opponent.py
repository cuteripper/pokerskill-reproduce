"""GTO-approximating opponent (consistent benchmark).
"""

import random
from typing import Optional, Tuple

from . import context_engine


class GTOApproxOpponent:
    def __init__(self, rng: Optional[random.Random] = None, equity_samples: int = 80,
                 aggression: float = 0.8):
        self._rng = rng or random.Random(0)
        self.equity_samples = equity_samples
        self.aggression = aggression

    def decide(self, hand, is_hero: bool = True) -> Tuple[str, Optional[float]]:
        acting_seat = hand.to_act
        req = hand.decision_request()
        ctx = context_engine.analyze(hand, acting_seat, equity_samples=self.equity_samples,
                                     rng=self._rng)
        eq = ctx.equity
        facing = ctx.facing_bet
        pot_odds = ctx.pot_odds
        tex = ctx.board_texture
        bluff_friendly = tex["monotone"] or tex["connected"] or tex["straight_possible"] or tex["top_rank"] >= 13
        r = self._rng.random()
        committed = req["to_act_in_pot"]
        pot = max(ctx.pot, 1.0)
        lo = req["raise_min"]
        hi = req["raise_max"]

        def _size(frac):
            return max(lo, min(hi, committed + frac * pot))

        if ctx.street == "preflop":
            if facing:
                if eq > pot_odds + 0.03:
                    if eq > 0.72 and "b" in req["legal_actions"] and r < 0.5 * self.aggression:
                        return "b", max(lo, min(hi, 6.0))
                    return "c", None
                return ("f" if "f" in req["legal_actions"] else "c"), None
            else:
                if eq > 0.45 and "b" in req["legal_actions"] and r < 0.8 * self.aggression:
                    return "b", max(lo, min(hi, 2.3))
                if eq > 0.25 and "c" in req["legal_actions"]:
                    return "c", None
                if "k" in req["legal_actions"]:
                    return "k", None
                if "b" in req["legal_actions"] and eq > 0.3 and r < 0.4:
                    return "b", max(lo, min(hi, 2.3))
                return ("c" if "c" in req["legal_actions"] else "k"), None

        if facing:
            if eq >= pot_odds + 0.02:
                if eq > 0.72 and "b" in req["legal_actions"] and r < 0.4 * self.aggression:
                    return "b", _size(0.8)
                return "c", None
            if bluff_friendly and eq < 0.35 and "b" in req["legal_actions"] and r < 0.12:
                return "b", _size(0.7)
            return ("f" if "f" in req["legal_actions"] else "c"), None
        else:
            if eq > 0.62 and "b" in req["legal_actions"] and r < 0.85 * self.aggression:
                return "b", _size(0.66)
            if eq < 0.4 and bluff_friendly and "b" in req["legal_actions"] and r < 0.25 * self.aggression:
                return "b", _size(0.7)
            if "k" in req["legal_actions"]:
                return "k", None
            if "b" in req["legal_actions"] and eq >= 0.4:
                return "b", _size(0.5)
            return ("k" if "k" in req["legal_actions"] else "c"), None
