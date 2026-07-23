"""PokerSkill reproduction CLI.

Usage:
  python -m pokerskill.cli play --method pokerskill --num-hands 500 --aivat
  python -m pokerskill.cli compare --num-hands 800
"""

import argparse
import asyncio
import csv
import os
import random
import sys

from .llm_client import OpenAICompatibleClient, llm_available
from .policy_rulebased import RuleBasedPolicy
from .opponent import GTOApproxOpponent
from .eval import run_battle


class LLMPolicy:
    def __init__(self, client: OpenAICompatibleClient, use_skills: bool, name: str):
        self.client = client
        self.use_skills = use_skills
        self.name = name

    async def decide(self, hand, is_hero=True):
        return await self.client.decide(hand, use_skills=self.use_skills, is_hero=is_hero)

    async def close(self):
        await self.client.close()


class NaiveBaselinePolicy:
    name = "Default-prompt (no-LLM baseline)"

    def __init__(self, rng=None, equity_samples=80):
        self._rng = rng or random.Random(0)
        self.equity_samples = equity_samples

    def decide(self, hand, is_hero=True):
        from . import context_engine
        seat = hand.to_act
        req = hand.decision_request()
        ctx = context_engine.analyze(hand, seat, equity_samples=self.equity_samples, rng=self._rng)
        eq = ctx.equity
        legal = req["legal_actions"]
        lo = req["raise_min"]
        hi = req["raise_max"]
        committed = req["to_act_in_pot"]
        pot = max(ctx.pot, 1.0)
        if hand.street == "preflop":
            if ctx.facing_bet:
                return ("c" if eq > 0.5 and "c" in legal else ("f" if "f" in legal else "c")), None
            if "b" in legal and eq > 0.6:
                return "b", max(lo, min(hi, 2.3))
            return ("c" if "c" in legal else ("k" if "k" in legal else legal[0])), None
        if ctx.facing_bet:
            return ("c" if eq > 0.55 and "c" in legal else ("f" if "f" in legal else "c")), None
        if "b" in legal and eq > 0.7:
            return "b", max(lo, min(hi, committed + 0.6 * pot))
        return ("k" if "k" in legal else ("c" if "c" in legal else "f")), None


def _make_agent(method: str, model=None, base_url=None, api_key=None, equity_samples=100):
    if method == "skills-only":
        return RuleBasedPolicy(equity_samples=equity_samples), "PokerSkill-Only (rule-based)"
    if method == "pokerskill":
        if llm_available() or api_key:
            if api_key:
                os.environ["OPENAI_API_KEY"] = api_key
            if base_url:
                os.environ["OPENAI_BASE_URL"] = base_url
            if model:
                os.environ["OPENAI_MODEL"] = model
            client = OpenAICompatibleClient(equity_samples=equity_samples)
            return LLMPolicy(client, use_skills=True, name="PokerSkill (LLM+skills)"), "PokerSkill (LLM+skills)"
        print("[warn] No OPENAI_API_KEY set -> 'pokerskill' falls back to skills-only (rule-based).",
              file=sys.stderr)
        return RuleBasedPolicy(equity_samples=equity_samples), "PokerSkill-Only (no LLM key)"
    if method == "default":
        if llm_available() or api_key:
            if api_key:
                os.environ["OPENAI_API_KEY"] = api_key
            if base_url:
                os.environ["OPENAI_BASE_URL"] = base_url
            if model:
                os.environ["OPENAI_MODEL"] = model
            client = OpenAICompatibleClient(equity_samples=equity_samples)
            return LLMPolicy(client, use_skills=False, name="Default-prompt (LLM, no skills)"), "Default-prompt (LLM, no skills)"
        return NaiveBaselinePolicy(equity_samples=equity_samples), "Default-prompt (no-LLM baseline)"
    raise ValueError(f"unknown method: {method}")


def _make_opponent(seed=1, equity_samples=60):
    return GTOApproxOpponent(rng=random.Random(seed), equity_samples=equity_samples)


async def _run_play(args):
    agent, agent_name = _make_agent(args.method, args.model, args.base_url, args.api_key,
                                    equity_samples=args.equity_samples)
    opp = _make_opponent(seed=args.seed + 999)
    print(f"Method: {agent_name} | Opponent: GTO-approx | Hands: {args.num_hands} | "
          f"AIVAT: {args.aivat} (M={args.aivat_m})")

    def progress(done, total):
        if done % max(1, total // 20) == 0:
            print(f"  ... {done}/{total}")

    result = await run_battle(agent, opp, args.num_hands, seed=args.seed,
                              use_aivat=args.aivat, aivat_m=args.aivat_m, progress=progress)
    result.method = agent_name
    print("\n" + result.summary())

    if args.output:
        with open(args.output, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["hand_id", "net_bb", "aivat_net_bb"])
            for i, n in enumerate(result.nets):
                a = result.adjusted[i] if result.adjusted else ""
                w.writerow([i, n, a])
        print(f"Wrote per-hand results -> {args.output}")
    if hasattr(agent, "close"):
        try:
            await agent.close()
        except Exception:
            pass


async def _run_compare(args):
    methods = ["skills-only", "default", "pokerskill"]
    print(f"Comparing methods vs GTO-approx opponent ({args.num_hands} hands each, "
          f"AIVAT={args.aivat})\n")
    results = []
    for m in methods:
        # fresh opponent for each method so RNG state does not carry over
        opp = _make_opponent(seed=args.seed + 999 + hash(m) % 10000)
        agent, agent_name = _make_agent(m, args.model, args.base_url, args.api_key,
                                        equity_samples=args.equity_samples)
        result = await run_battle(agent, opp, args.num_hands, seed=args.seed + hash(m) % 1000,
                                  use_aivat=args.aivat, aivat_m=args.aivat_m)
        result.method = agent_name
        results.append(result)
        print(result.summary())
        if hasattr(agent, "close"):
            try:
                await agent.close()
            except Exception:
                pass
    print("\n=== Summary (mbb/hand; higher is better) ===")
    print(f"{'Method':<34}{'raw':>14}{'AIVAT':>14}")
    for r in results:
        raw = f"{r.raw_mbb:+.1f}±{r.raw_stderr:.1f}"
        aiv = f"{r.aivat_mbb:+.1f}±{r.aivat_stderr:.1f}" if r.used_aivat else "-"
        print(f"{r.method:<34}{raw:>14}{aiv:>14}")


def main():
    p = argparse.ArgumentParser(prog="pokerskill", description="PokerSkill reproduction (HUNL)")
    sub = p.add_subparsers(dest="cmd")

    play = sub.add_parser("play", help="Play agent vs GTO-approx opponent")
    play.add_argument("--method", "-m", default="skills-only",
                      choices=["pokerskill", "default", "skills-only"])
    play.add_argument("--num-hands", "-n", type=int, default=500)
    play.add_argument("--model", type=str, default=None)
    play.add_argument("--base-url", type=str, default=None)
    play.add_argument("--api-key", type=str, default=None)
    play.add_argument("--seed", type=int, default=0)
    play.add_argument("--aivat", action="store_true", help="Use AIVAT variance reduction")
    play.add_argument("--aivat-m", type=int, default=20)
    play.add_argument("--equity-samples", type=int, default=100)
    play.add_argument("--output", "-o", type=str, default="")

    cmp_ = sub.add_parser("compare", help="Compare all three methods")
    cmp_.add_argument("--num-hands", "-n", type=int, default=500)
    cmp_.add_argument("--model", type=str, default=None)
    cmp_.add_argument("--base-url", type=str, default=None)
    cmp_.add_argument("--api-key", type=str, default=None)
    cmp_.add_argument("--seed", type=int, default=0)
    cmp_.add_argument("--aivat", action="store_true")
    cmp_.add_argument("--aivat-m", type=int, default=20)
    cmp_.add_argument("--equity-samples", type=int, default=100)

    args = p.parse_args()
    if args.cmd == "play":
        asyncio.run(_run_play(args))
    elif args.cmd == "compare":
        asyncio.run(_run_compare(args))
    else:
        p.print_help()


if __name__ == "__main__":
    main()
