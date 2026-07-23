"""Heads-up No-Limit Texas Hold'em (HUNL) game engine, 200 BB starting stacks.

Positions: BTN = small blind (acts first preflop), BB = big blind (acts first postflop).
Blinds: SB = 0.5 BB, BB = 1.0 BB. Amounts are in big-blinds (BB).
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import copy
import random

from .cards import make_deck

BB = 1.0
SB = 0.5
START_STACK = 200.0

STREETS = ["preflop", "flop", "turn", "river"]


class IllegalAction(Exception):
    pass


@dataclass
class Player:
    seat: int          # 0 = BTN/SB, 1 = BB
    position: str      # 'BTN' or 'BB'
    hole: List[str] = field(default_factory=list)
    stack: float = START_STACK
    in_pot: float = 0.0          # total chips committed this hand
    prev_committed: float = 0.0  # committed before current street
    folded: bool = False
    allin: bool = False
    has_acted: bool = False

    def street_committed(self) -> float:
        return self.in_pot - self.prev_committed


class Hand:
    def __init__(self, rng, hero_seat=0):
        self.rng = rng
        self.hero_seat = hero_seat
        self.players = [
            Player(seat=0, position="BTN"),
            Player(seat=1, position="BB"),
        ]
        # post blinds
        self.players[0].in_pot = SB
        self.players[0].stack -= SB
        self.players[1].in_pot = BB
        self.players[1].stack -= BB
        self.board: List[str] = []
        self.street = "preflop"
        self.bet_to = BB          # current bet level to match (BB posted)
        self.prev_bet_to = 0.0
        self._last_full_increment = BB
        self._reopen = True
        self.to_act = 0           # BTN acts first preflop
        self.action_history: List[str] = ["post SB", "post BB"]
        self.terminal = False
        self.result = None        # 'fold' or 'showdown'
        self._deal()

    def _deal(self):
        deck = make_deck()
        self.rng.shuffle(deck)
        self.players[0].hole = [deck[0], deck[1]]
        self.players[1].hole = [deck[2], deck[3]]
        self.board = []
        self._flop_cards = deck[4:7]
        self._turn_card = deck[7]
        self._river_card = deck[8]

    # ---- betting helpers ----
    def active_players(self):
        return [p for p in self.players if not p.folded and not p.allin]

    def is_showdown_imminent(self):
        return len([p for p in self.players if not p.folded]) == 2

    def street_committed(self, p):
        return p.street_committed()

    def call_amount(self, p):
        return self.bet_to - p.street_committed()

    def raise_min_total(self, p):
        if self.bet_to == 0:
            return BB  # opening bet minimum = 1 BB
        return self.bet_to + max(BB, self.bet_to - self.prev_bet_to)

    def raise_max_total(self, p):
        return p.in_pot + p.stack  # all-in target

    def can_raise(self, p):
        if p.allin:
            return False
        if not self._reopen and self.bet_to > 0:
            return False
        return self.raise_min_total(p) <= self.raise_max_total(p) + 1e-9

    def legal_actions(self, p=None):
        p = p or self.players[self.to_act]
        acts = []
        sc = p.street_committed()
        if sc < self.bet_to - 1e-9:  # facing a bet
            acts.append("f")
            acts.append("c")
            if self.can_raise(p):
                acts.append("b")
        else:  # can check (no bet to call)
            acts.append("k")
            if self.bet_to == 0 and self.can_raise(p):
                acts.append("b")
        return acts

    # ---- applying actions ----
    def apply(self, action: str, amount: Optional[float] = None):
        if self.terminal:
            raise IllegalAction("hand is over")
        p = self.players[self.to_act]
        legal = self.legal_actions(p)
        if action not in legal:
            raise IllegalAction(f"action {action!r} not legal; options={legal}")
        if action == "f":
            p.folded = True
            self.action_history.append(f"P{p.seat} fold")
        elif action == "k":
            self.action_history.append(f"P{p.seat} check")
        elif action == "c":
            add = self.call_amount(p)
            p.in_pot += add
            p.stack -= add
            self.action_history.append(f"P{p.seat} call {add:.2f}")
        elif action == "b":
            target = amount if amount is not None else self.raise_min_total(p)
            target = max(target, self.raise_min_total(p))
            target = min(target, self.raise_max_total(p))
            add = target - p.street_committed()
            if add >= p.stack - 1e-9:
                add = p.stack
                p.allin = True
            p.in_pot += add
            p.stack -= add
            if target > self.bet_to + 1e-9:
                increment = target - self.bet_to
                insufficient = increment < self._last_full_increment - 1e-9
                self.prev_bet_to = self.bet_to
                self.bet_to = target
                for q in self.players:
                    if q is not p and not q.folded and not q.allin:
                        q.has_acted = False
                if insufficient:
                    self._reopen = False
                else:
                    self._last_full_increment = increment
                    self._reopen = True
                self.action_history.append(f"P{p.seat} raise to {target:.2f}")
            else:
                self.action_history.append(f"P{p.seat} bet {target:.2f}")
        p.has_acted = True
        self._step_turn()
        return self

    def _step_turn(self):
        # check terminal by fold
        live = [p for p in self.players if not p.folded]
        if len(live) == 1:
            self.terminal = True
            self.result = "fold"
            return
        # check all-in (no more decisions possible)
        if len(self.active_players()) == 0:
            self._runout_to_end()
            return
        # round complete?
        active = self.active_players()
        round_done = all(
            abs(q.street_committed() - self.bet_to) < 1e-9 and q.has_acted
            for q in active
        )
        if round_done:
            self._advance_street()
            return
        # next active player to act
        n = len(self.players)
        nxt = (self.to_act + 1) % n
        for _ in range(n):
            q = self.players[nxt]
            if not q.folded and not q.allin:
                self.to_act = nxt
                return
            nxt = (nxt + 1) % n

    def _advance_street(self):
        if self.street == "river":
            self.terminal = True
            self.result = "showdown"
            return
        idx = STREETS.index(self.street)
        self.street = STREETS[idx + 1]
        if self.street == "flop":
            self.board = list(self._flop_cards)
        elif self.street == "turn":
            self.board.append(self._turn_card)
        elif self.street == "river":
            self.board.append(self._river_card)
        for p in self.players:
            p.prev_committed = p.in_pot
            p.has_acted = False
        self.bet_to = 0.0
        self.prev_bet_to = 0.0
        self._last_full_increment = BB
        self._reopen = True
        # postflop: BB acts first
        self.to_act = 1 if self.players[0].folded else 1
        if self.players[1].folded:
            self.to_act = 0
        self.action_history.append(f"-- {self.street} --")

    def _runout_to_end(self):
        while self.street != "river":
            self._advance_street()
        self.terminal = True
        self.result = "showdown"

    # ---- payout ----
    def net_for_seat(self, seat: int) -> float:
        """Net winnings in BB for the player in `seat` (0 = BTN, 1 = BB)."""
        if not self.terminal:
            raise IllegalAction("hand not finished")
        hero = self.players[seat]
        vill = self.players[1 - seat]
        c1, c2 = hero.in_pot, vill.in_pot
        if self.result == "fold":
            if hero.folded:
                return -c1
            else:
                return c2
        # showdown
        from .cards import evaluate_hand
        h1 = evaluate_hand(hero.hole + self.board)
        h2 = evaluate_hand(vill.hole + self.board)
        m = min(c1, c2)
        if h1 > h2:
            return m
        elif h2 > h1:
            return -m
        else:
            return 0.0

    def net_for_hero(self) -> float:
        """Hero's net winnings in BB for this completed hand."""
        return self.net_for_seat(self.hero_seat)

    # ---- decision request (schema-compatible) ----
    def decision_request(self) -> dict:
        hero = self.players[self.hero_seat]
        p = self.players[self.to_act]
        legal = self.legal_actions(p)
        raise_min = self.raise_min_total(p) if "b" in legal else None
        raise_max = self.raise_max_total(p) if "b" in legal else None
        return {
            "hand_id": getattr(self, "hand_id", 0),
            "street": self.street,
            "hero_position": hero.position,
            "hero_hole_cards": "".join(hero.hole),
            "board_cards": "".join(self.board),
            "pot": sum(pl.in_pot for pl in self.players),
            "hero_stack": hero.stack,
            "villain_stack": self.players[1 - self.hero_seat].stack,
            "to_act_position": p.position,
            "to_act_stack": p.stack,
            "to_act_in_pot": p.in_pot,
            "to_act_committed_this_street": p.street_committed(),
            "legal_actions": legal,
            "raise_min": raise_min,
            "raise_max": raise_max,
            "action_history": list(self.action_history),
            "street_to_match": self.bet_to,
        }

    def clone(self):
        return copy.deepcopy(self)


def play_hand(hero_policy, villain_policy, rng, hero_seat=0, hand_id=0):
    """Play one full hand. Policies: decide(state_dict, is_hero) -> (action, amount|None)."""
    hand = Hand(rng, hero_seat=hero_seat)
    hand.hand_id = hand_id
    while not hand.terminal:
        p = hand.players[hand.to_act]
        is_hero = (hand.to_act == hero_seat)
        policy = hero_policy if is_hero else villain_policy
        if hasattr(policy, "decide"):
            action, amount = policy.decide(hand, is_hero=is_hero)
        else:
            action, amount = policy(hand, is_hero=is_hero)
        hand.apply(action, amount)
    return hand.net_for_hero(), hand