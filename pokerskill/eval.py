"""Evaluation harness: play agent vs opponent, measure mbb/hand with optional AIVAT.
"""

import asyncio
import random
import statistics
from dataclasses import dataclass, field
from typing import List, Optional, Callable

from .engine import Hand, play_hand


async def _adecide(policy, hand, is_hero):
    res = policy.decide(hand, is_hero=is_hero)
    if hasattr(res, "__await__"):
        res = await res
    return res


async def run_hand(agent_policy, opponent_policy, rng, hero_seat, hand_id,
                   record_trajectory=False):
    hand = Hand(rng, hero_seat=hero_seat)
    hand.hand_id = hand_id
    trajectory = []
    while not hand.terminal:
        is_agent = (hand.to_act == hero_seat)
        policy = agent_policy if is_agent else opponent_policy
        if record_trajectory and is_agent:
            snapshot = hand.clone()
        action, amount = await _adecide(policy, hand, is_hero=is_agent)
        if record_trajectory and is_agent:
            trajectory.append((snapshot, action, amount))
        hand.apply(action, amount)
    return hand.net_for_hero(), trajectory


@dataclass
class BattleResult:
    method: str
    num_hands: int
    nets: List[float] = field(default_factory=list)
    adjusted: List[float] = field(default_factory=list)
    used_aivat: bool = False

    @property
    def raw_mbb(self):
        return statistics.mean(self.nets) * 1000 if self.nets else 0.0

    @property
    def raw_stderr(self):
        if len(self.nets) < 2:
            return 0.0
        return statistics.stdev(self.nets) / (len(self.nets) ** 0.5) * 1000

    @property
    def aivat_mbb(self):
        return statistics.mean(self.adjusted) * 1000 if self.adjusted else 0.0

    @property
    def aivat_stderr(self):
        if len(self.adjusted) < 2:
            return 0.0
        return statistics.stdev(self.adjusted) / (len(self.adjusted) ** 0.5) * 1000

    def summary(self):
        if self.used_aivat:
            return (
                f"[{self.method}] N={self.num_hands} | "
                f"raw {self.raw_mbb:+.1f} +/- {self.raw_stderr:.1f} mbb/hand | "
                f"AIVAT {self.aivat_mbb:+.1f} +/- {self.aivat_stderr:.1f} mbb/hand"
            )
        return (
            f"[{self.method}] N={self.num_hands} | "
            f"raw {self.raw_mbb:+.1f} +/- {self.raw_stderr:.1f} mbb/hand"
        )


async def run_battle(agent_policy, opponent_policy, num_hands: int, seed: int = 0,
                     use_aivat: bool = False, aivat_m: int = 20, progress=None):
    rng = random.Random(seed)
    nets = []
    adjusted = []
    for i in range(num_hands):
        hero_seat = i % 2
        record = use_aivat
        net, traj = await run_hand(agent_policy, opponent_policy, rng, hero_seat, i,
                                   record_trajectory=record)
        nets.append(net)
        if use_aivat:
            d = 0.0
            if traj:
                from .aivat import aivat_adjust
                d = aivat_adjust(traj, M=aivat_m, seed=seed + i)
            adjusted.append(net - d)
        if progress and (i + 1) % max(1, num_hands // 20) == 0:
            progress(i + 1, num_hands)
    return BattleResult(method=getattr(agent_policy, "name", "agent"), num_hands=num_hands,
                        nets=nets, adjusted=adjusted, used_aivat=use_aivat)
