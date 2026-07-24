"""Deterministic context engine: analyzes the current game state and extracts the
features used to retrieve relevant skill fragments (PokerSkill Layer 1-5 selection).
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
import random

from .cards import (
    evaluate_hand,
    hand_name,
    card_rank,
    RANKS,
    estimate_equity,
)


def _board_texture(board: List[str]) -> Dict:
    if not board:
        return {"paired": False, "monotone": False, "two_tone": False,
                "connected": False, "flush_possible": False, "straight_possible": False,
                "top_rank": 0, "n_cards": 0}
    ranks = [card_rank(c) for c in board]
    suits = [c[1] for c in board]
    from collections import Counter
    rc = Counter(ranks)
    sc = Counter(suits)
    paired = any(v >= 2 for v in rc.values())
    monotone = any(v >= 3 for v in sc.values())
    two_tone = sum(1 for v in sc.values() if v >= 2) >= 1 and not monotone
    flush_possible = any(v >= 2 for v in sc.values())
    uniq = sorted(set(ranks))
    longest = 1
    cur = 1
    for i in range(1, len(uniq)):
        if uniq[i] - uniq[i - 1] == 1:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 1
    if set([14, 2, 3, 4, 5]).issubset(set(ranks)):
        longest = max(longest, 5)
    straight_possible = longest >= 3 and len(uniq) >= 3
    return {
        "paired": paired,
        "monotone": monotone,
        "two_tone": two_tone,
        "connected": longest >= 3,
        "flush_possible": flush_possible,
        "straight_possible": straight_possible,
        "top_rank": max(ranks),
        "n_cards": len(board),
    }


def _made_hand_desc(hole: List[str], board: List[str]) -> str:
    if len(hole) + len(board) < 5:
        cards = hole + board
        if len(cards) < 5:
            return "drawing hand"
    return hand_name(evaluate_hand(hole + board))


def _summarize_action_line(history: List[str]) -> str:
    pre = [a for a in history if a.startswith("P")]
    raises = sum(1 for a in pre if "raise" in a)
    bets = sum(1 for a in pre if "bet" in a)
    calls = sum(1 for a in pre if "call" in a)
    folds = sum(1 for a in pre if "fold" in a)
    if folds:
        return "opponent folded"
    if raises >= 2:
        return "3-bet (or more) pot"
    if raises == 1 or bets >= 1:
        return "raised / bet pot"
    if calls >= 1:
        return "limped / called pot"
    return "checked through"


@dataclass
class Context:
    street: str
    hero_position: str
    to_act_position: str
    pot: float
    hero_stack: float
    villain_stack: float
    effective_stack: float
    facing_bet: bool
    call_amount: float
    pot_odds: float
    spr: float
    board: List[str]
    hero_hole: List[str]
    board_texture: Dict
    made_hand: str
    equity: float
    equity_samples: int
    action_line: str
    preflop_scenario: str = ""
    recommended_actions: List[str] = field(default_factory=list)
    viable_note: str = ""
    hand_class_note: str = ""
    budget_info: Optional[dict] = None

    def brief(self) -> str:
        txt = (
            f"Street: {self.street} | Hero: {self.hero_position} | To act: {self.to_act_position}\n"
            f"Pot: {self.pot:.2f} BB | Eff stack: {self.effective_stack:.1f} BB\n"
        )
        if self.facing_bet:
            txt += f"Facing bet of {self.call_amount:.2f} BB | Pot odds: {self.pot_odds*100:.1f}%\n"
        else:
            txt += "No bet to call (can check).\n"
        if self.street != "preflop":
            txt += (
                f"SPR: {self.spr:.2f} | Board: {''.join(self.board) or '-'} "
                f"({'paired ' if self.board_texture['paired'] else ''}"
                f"{'monotone ' if self.board_texture['monotone'] else ''}"
                f"{'connected ' if self.board_texture['connected'] else ''}"
                f"{'flush-possible ' if self.board_texture['flush_possible'] else ''}"
                f"{'straight-possible' if self.board_texture['straight_possible'] else ''})\n"
            )
            txt += f"Made hand: {self.made_hand} | Est. equity vs 1 opp: {self.equity*100:.1f}%\n"
        else:
            txt += f"Made hand: {self.made_hand}\n"
        txt += f"Action line: {self.action_line}\n"
        return txt


def analyze(hand, hero_seat: int, equity_samples: int = 120, rng: Optional[random.Random] = None):
    rng = rng or random
    hero = hand.players[hero_seat]
    vill = hand.players[1 - hero_seat]
    req = hand.decision_request()
    board = list(hand.board)
    pot = sum(p.in_pot for p in hand.players)
    facing = req["street_to_match"] > hero.street_committed() + 1e-9
    call_amount = req["street_to_match"] - hero.street_committed() if facing else 0.0
    pot_odds = (call_amount / (pot + call_amount)) if (facing and pot + call_amount > 0) else 0.0
    eff = min(hero.stack, vill.stack)
    spr = (eff / pot) if pot > 0 else 99.0
    tex = _board_texture(board)
    made = _made_hand_desc(hero.hole, board)
    equity = 0.0
    if req["street"] == "preflop":
        equity = estimate_equity(hero.hole, [], n_opponents=1, n_samples=equity_samples, rng=rng)
        preflop_scenario = _preflop_scenario(req, hero.position)
    else:
        equity = estimate_equity(hero.hole, board, n_opponents=1, n_samples=equity_samples, rng=rng)
        preflop_scenario = ""
    return Context(
        street=req["street"],
        hero_position=hero.position,
        to_act_position=req["to_act_position"],
        pot=pot,
        hero_stack=hero.stack,
        villain_stack=vill.stack,
        effective_stack=eff,
        facing_bet=facing,
        call_amount=call_amount,
        pot_odds=pot_odds,
        spr=spr,
        board=board,
        hero_hole=list(hero.hole),
        board_texture=tex,
        made_hand=made,
        equity=equity,
        equity_samples=equity_samples,
        action_line=_summarize_action_line(req["action_history"]),
        preflop_scenario=preflop_scenario,
    )


def _preflop_scenario(req: dict, hero_pos: str) -> str:
    hist = " ".join(req["action_history"])
    if hero_pos == "BTN":
        if "raise" in hist:
            return "BTN open-raise"
        return "BTN first-in (open)"
    else:
        if "raise" in hist:
            return "BB facing a raise (defend/3-bet)"
        return "BB facing open (defend)"
