"""AIVAT-style variance reduction.
"""

import random
from typing import List, Tuple, Optional

from .engine import Hand
from .cards import evaluate_hand


class _RolloutPolicy:
    def __init__(self, rng: random.Random):
        self._rng = rng

    def decide(self, hand, is_hero: bool = True):
        acting_seat = hand.to_act
        req = hand.decision_request()
        legal = req["legal_actions"]
        hero = hand.players[acting_seat]
        try:
            cat = evaluate_hand(hero.hole + hand.board)[0]
        except Exception:
            cat = 0
        r = self._rng.random()
        lo = req["raise_min"]
        hi = req["raise_max"]
        committed = req["to_act_in_pot"]
        pot = max(req["pot"], 1.0)

        def _size(frac):
            return max(lo, min(hi, committed + frac * pot))

        if hand.street == "preflop":
            if "b" in legal and r < 0.5:
                return "b", max(lo, min(hi, 2.3))
            if "c" in legal:
                return "c", None
            if "k" in legal:
                return "k", None
            return legal[0], None
        strong = cat >= 1
        if "b" in legal and strong and r < 0.6:
            return "b", _size(0.6)
        if "c" in legal:
            return "c", None
        if "k" in legal:
            return "k", None
        return ("f" if "f" in legal else legal[0]), None


def _rollout_value(snapshot: Hand, first_action: str, first_amount, agent_rp, opp_rp,
                   rng) -> float:
    h = snapshot.clone()
    h.apply(first_action, first_amount)
    while not h.terminal:
        is_agent = (h.to_act == h.hero_seat)
        pol = agent_rp if is_agent else opp_rp
        a, amt = pol.decide(h, is_hero=is_agent)
        h.apply(a, amt)
    return h.net_for_hero()


def aivat_adjust(hand_trajectory: List[Tuple[Hand, str, Optional[float]]],
                 agent_rp=None, opp_rp=None, M: int = 20, seed: int = 0) -> float:
    rng = random.Random(seed)
    if agent_rp is None or opp_rp is None:
        rp = _RolloutPolicy(rng)
        agent_rp = opp_rp = rp
    d = 0.0
    for snapshot, taken_action, taken_amount in hand_trajectory:
        sreq = snapshot.decision_request()
        legal = sreq["legal_actions"]
        a_hat, _ = agent_rp.decide(snapshot, is_hero=True)
        if a_hat not in legal:
            a_hat = legal[0]
        vals = {}
        for a in legal:
            total = 0.0
            for _ in range(M):
                amt = taken_amount if a == taken_action else None
                if a == "b" and amt is None:
                    lo = sreq["raise_min"]
                    hi = sreq["raise_max"]
                    committed = sreq["to_act_in_pot"]
                    pot = max(sreq["pot"], 1.0)
                    amt = max(lo, min(hi, committed + 0.66 * pot))
                total += _rollout_value(snapshot, a, amt, agent_rp, opp_rp, rng)
            vals[a] = total / M
        d += vals.get(taken_action, 0.0) - vals.get(a_hat, 0.0)
    return d
