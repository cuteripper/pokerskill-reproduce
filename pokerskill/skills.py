"""PokerSkill layered skill library.

Mirrors the paper's 5-layer priority architecture:
P1 (Always)       : game rules, execution framework, output format
P2 (Preflop)      : GTO-style range guidance for the detected scenario
P3 (Postflop)     : general principles + hand-strength evaluation
P4 (Postflop)     : targeted strategy (aggression/defense budget, viable options)
P5 (River)        : bluff / bluff-catch guidelines
"""

from typing import List, Tuple, Dict, Optional
from .core.hand_analyzer import analyze_hand
from .core.board_analyzer import analyze_board
from .core.budget_system import calculate_budget


# ----------------------------------------------------------------------------
# Budget adapter: bridge the engine's Context to the legacy budget_system API.
# ----------------------------------------------------------------------------
def _context_to_budget_inputs(ctx, req: dict) -> tuple:
    """Build (state, hand_analysis, board_analysis, action_line) dicts that the
    legacy core.budget_system.calculate_budget expects, from a Context + req."""
    hole_str = "".join(ctx.hero_hole)
    board_str = "".join(ctx.board)

    hand_analysis = analyze_hand(hole_str, board_str)
    board_analysis = analyze_board(board_str)

    # Reconstruct a 'state' dict in the legacy schema.
    state = {
        "street": ctx.street,
        "legal_actions": req["legal_actions"],
        "pot": ctx.pot,
        "hero_stack": ctx.hero_stack,
        "villain_stack": ctx.villain_stack,
        "raise_min": req.get("raise_min"),
        "raise_max": req.get("raise_max"),
        "action_history": req.get("action_history", []),
    }

    # Reconstruct an 'action_line' dict with the fields budget_system reads.
    raises = sum(1 for a in req.get("action_history", []) if "raise" in a)
    calls = sum(1 for a in req.get("action_history", []) if "call" in a)
    if raises >= 3:
        pot_type = "3bet_pot"
    elif raises == 2:
        pot_type = "2bet_pot"
    elif raises == 1 and calls >= 1:
        pot_type = "raised_pot"
    elif calls >= 2:
        pot_type = "multiway_pot"
    else:
        pot_type = "uncalled_bet" if raises == 1 else "checked_pot"

    action_line = {
        "action_history": req.get("action_history", []),
        "pot_type": pot_type,
        "stack_to_pot_ratio": ctx.spr,
        "scenario": ctx.action_line,
        "barrel_count": raises,  # approximation: count raises as barrels
        "raise_count": raises,
    }
    return state, hand_analysis, board_analysis, action_line


def _compute_budget(ctx, req: dict) -> Optional[dict]:
    """Compute the attack/defense budget for the current state, or None if the
    budget system cannot be applied (e.g. preflop with no board)."""
    try:
        state, hand_analysis, board_analysis, action_line = _context_to_budget_inputs(ctx, req)
        return calculate_budget(state, hand_analysis, board_analysis, action_line)
    except Exception:
        return None

P1_SYSTEM = """You are an expert heads-up No-Limit Texas Hold'em (HUNL) player.
The game is 200 BB effective, blinds 0.5 / 1.0 BB. You are playing one opponent.

OBJECTIVE: maximize expected value (winnings in big-blinds, BB) over many hands.
Losses are measured in mbb/hand (milli-big-blinds per hand); 1000 mbb = 1 BB.

OUTPUT FORMAT (strict JSON, no prose outside the JSON):
  {"action": "f"|"k"|"c"|"b", "amount": <number|null>, "reasoning": "<1 sentence>"}
  - f = fold, k = check, c = call, b = bet/raise.
  - For "b", "amount" is your TOTAL bet/raise size in BB (the level your chips reach),
    and must lie within [raise_min, raise_max]. Omit/zero for f/k/c.
  - Only choose actions from the "Legal actions" list.

You must decide using the structured poker skills provided below. The skills constrain
you to reasonable actions; do not invent plays outside them.
"""

PREFLOP_GUIDANCE = {
    "BTN first-in (open)": (
        "PREFLOP (BTN, first to act): You are the small blind. Open-raise with a wide, "
        "balanced range -- roughly the top ~60-70% of hands: all pairs, all suited "
        "Aces/Kings/Queens/Jacks, suited connectors 54s+, most broadways (AT+, KT+, QTs+), "
        "and reasonable suited gappers. Size the open to about 2.2-2.5 BB. Fold only the "
        "very worst offsuit trash (72o, 82o, 92o, 83o). Occasionally limp (call) with a "
        "small fraction of speculative hands."
    ),
    "BTN open-raise": (
        "PREFLOP (BTN, already raised): You hold an opening range. Continue for value with "
        "strong hands (TT+, AQ+) and apply pressure with some bluffs; otherwise proceed to "
        "the flop by calling or folding to further aggression per pot odds."
    ),
    "BB facing open (defend)": (
        "PREFLOP (BB, facing a BTN open): You have already posted the big blind, so calling "
        "to close the action is cheap. Defend wide -- call with ~the top ~55-65% of hands: "
        "all pairs, any Ace, any King, suited connectors/broadways, and most Qx/ Jx suited. "
        "3-bet (raise) for value with TT+, AQs+, AKo and as an occasional bluff with suited "
        "Aces or wheel aces. Fold the worst offsuit garbage."
    ),
    "BB facing a raise (defend/3-bet)": (
        "PREFLOP (BB, facing a raise): Re-raise (3-bet) for value with TT+, AQs+, AKo and "
        "some bluffs; otherwise call or fold based on pot odds and your hand's playability."
    ),
    "": (
        "PREFLOP: Play a balanced, position-aware range. With strength, build the pot; with "
        "weakness, minimize loss."
    ),
}

def _hand_class_note(ctx) -> str:
    """Use the existing 23+ class hand analyzer to enrich P3."""
    try:
        from .core.hand_analyzer import analyze_hand
        hole_str = "".join(ctx.hero_hole)
        board_str = "".join(ctx.board)
        info = analyze_hand(hole_str, board_str)
        return (
            f"{info.get('hand_class', 'unknown')} "
            f"(category={info.get('hand_category', 'unknown')}, "
            f"strength={info.get('strength', 0):.2f}, "
            f"draws={info.get('draws', {})})"
        )
    except Exception:
        return ""


def build_p3_postflop(hand_class_note: str = "") -> str:
    note = f"\nDETAILED HAND CLASS: {hand_class_note}\n" if hand_class_note else ""
    return (
        "POSTFLOP GENERAL PRINCIPLES:\n"
        "- Classify your hand: STRONG (top pair good kicker+, overpair, two pair+, flush/straight),\n"
        "  MEDIUM (weak top pair, second pair, decent draw), or WEAK (high card / missed).\n"
        "- Use the estimated equity vs one opponent supplied in the context. Equity thresholds:\n"
        "  > 66% strong; 40-66% medium; < 40% weak (without a draw).\n"
        "- Count your OUTS for draws: flush draw ~9 outs (~18% by turn, ~35% by river);\n"
        "  open-ended straight draw ~8 outs; gutshot ~4 outs. A draw that reaches ~35% equity by the\n"
        "  river is a legitimate semi-bluff candidate.\n"
        "- Pot odds: call only when your equity >= pot odds. SPR guides commitment: low SPR (< 3)\n"
        "  favours committing with top pair+; high SPR favours caution with marginal hands.\n"
        "- Position matters: in position (BTN) you can value-bet thinner and bluff more; out of\n"
        "  position (BB) you should bet more for protection and check back more marginal hands.\n"
        + note
    )


P3_POSTFLOP = build_p3_postflop()


def _detailed_hand_note(ctx) -> str:
    """Add the existing 23+ class hand analyzer output for richer context."""
    hole = "".join(ctx.board)  # ctx.board is list of str cards
    # We need hero hole cards from engine state; ctx does not store them, so return empty.
    return ""


def _budget_allows(budget_info: Optional[dict], action: str) -> Tuple[bool, str]:
    """Check whether the attack/defense budget allows an action. Returns (allowed, reason)."""
    if budget_info is None:
        return True, ""
    viable = budget_info.get("viable_actions", {}).get(action)
    if viable is None:
        return True, ""  # action not in viable map (e.g. f/k) -> unrestricted
    return bool(viable.get("allowed", True)), viable.get("reason", "")


def _filter_by_budget(rec: List[str], budget_info: Optional[dict], facing: bool) -> List[str]:
    """Drop actions the budget system disallows, but always keep a safe fallback.

    - 'b' (bet/raise) needs attack budget; if disallowed it is removed.
    - 'c' (call) needs defense budget; if disallowed it is removed (favor fold).
    - 'f'/'k' are always allowed.
    The function guarantees at least one safe action remains.
    """
    if budget_info is None:
        return rec
    filtered = []
    for a in rec:
        ok, _ = _budget_allows(budget_info, a)
        if ok:
            filtered.append(a)
    if filtered:
        return filtered
    # Budget exhausted every recommended action: fall back to the safest free action.
    # 'k' (check) and 'f' (fold) are never budget-restricted.
    if facing:
        return ["f"]
    return ["k"]


def select_targeted_strategy(ctx, budget_info: Optional[dict] = None) -> Tuple[str, List[str], str]:
    eq = ctx.equity
    facing = ctx.facing_bet
    tex = ctx.board_texture
    bluff_friendly = tex["monotone"] or tex["connected"] or tex["straight_possible"] or tex["top_rank"] >= 13
    rec: List[str] = []

    if ctx.street == "preflop":
        return ("", ["f", "c", "b"], "Preflop sizing 2.2-2.5 BB open; 3-bet to ~3x open.")

    if eq > 0.66:
        frag = (
            "TARGETED STRATEGY (STRONG): You have a value hand. Bet or raise for value. "
            "Size about 50-75% of the pot for value; larger (75-100%) when you want to get "
            "committed given a low SPR. Do not slow-play monsters out of position."
        )
        rec = ["b"] if not facing else ["b", "c"]
        sizing = "Value bet/raise 50-100% pot."
    elif eq >= 0.40:
        frag = (
            "TARGETED STRATEGY (MEDIUM): You have a medium-strength hand or a draw. "
            "Check or call to realize equity; only continue if pot odds justify a call. "
            "With a strong draw (>= 8 outs) you may semi-bluff by betting/raising. Avoid "
            "bluffing off chips with marginal made hands."
        )
        rec = ["c", "k"] if facing else ["k", "b"]
        if tex["flush_possible"] or tex["straight_possible"]:
            rec = ["c", "k", "b"] if facing else ["k", "b"]
        sizing = "Mostly check/call; semi-bluff bet 50-66% pot with draws."
    else:
        if bluff_friendly and not facing:
            frag = (
                "TARGETED STRATEGY (WEAK, bluff spot): Your hand is weak but the board "
                "texture supports a believable story (monotone / connected / scare card). "
                "Consider a bluff bet of 60-75% pot with good blockers; otherwise check and "
                "give up. Never bluff-call."
            )
            rec = ["b", "k"]
            sizing = "Bluff 60-75% pot, or check-fold."
        elif bluff_friendly and facing:
            frag = (
                "TARGETED STRATEGY (WEAK, facing bet): With a weak hand you should usually "
                "fold. A rare bluff-raise is only justified with strong blockers on a "
                "bluff-friendly board; otherwise fold."
            )
            rec = ["f", "b"]
            sizing = "Default fold; rare bluff-raise only with blockers."
        else:
            frag = (
                "TARGETED STRATEGY (WEAK): Your hand is weak and the board does not support "
                "a believable bluff. Check if possible; otherwise fold. Do not call down "
                "with ace-high with no draw."
            )
            rec = ["f", "k"] if facing else ["k", "f"]
            sizing = "Check-fold / fold."

    # Apply attack/defense budget as a hard constraint on the recommendation.
    rec = _filter_by_budget(rec, budget_info, facing)

    # Enrich the fragment with the budget summary when available.
    if budget_info is not None:
        rem = budget_info.get("remaining_budget", {})
        frag += (
            f" [Budget: attack {rem.get('attack', 0)}%, "
            f"defense {rem.get('defense', 0)}% remaining.]"
        )
    return frag, rec, sizing


def river_guidance(ctx) -> Tuple[str, List[str], str]:
    eq = ctx.equity
    facing = ctx.facing_bet
    tex = ctx.board_texture
    bluff_friendly = tex["monotone"] or tex["connected"] or tex["top_rank"] >= 13
    if facing:
        frag = (
            "RIVER (facing bet): Bluff-catch with hands that beat the opponent's bluffing "
            "range -- i.e. a pair or better that is not strong enough to value-raise. Call "
            "if your hand beats roughly the top of their value range is unlikely and you "
            "block bluffs; otherwise fold. Never call with a total airball unless you have "
            "specific read."
        )
        rec = ["c", "f"]
        if eq > 0.55:
            rec = ["c", "b"]
            frag += " With a strong river hand, raise for value."
        sizing = "Call to bluff-catch; raise for value with nuts."
    else:
        if eq > 0.6:
            frag = (
                "RIVER (your turn): You have a strong made hand -- bet for value, size "
                "60-100% pot to extract maximally."
            )
            rec = ["b", "k"]
            sizing = "Value bet 66-100% pot."
        elif bluff_friendly:
            frag = (
                "RIVER (your turn, bluff spot): Missed your draw but the board supports a "
                "believable story and you have blockers. Fire a bluff bet of 66-100% pot; "
                "otherwise check."
            )
            rec = ["b", "k"]
            sizing = "Bluff 66-100% pot, or check."
        else:
            frag = (
                "RIVER (your turn, weak): No showdown value and no bluff case -- check and "
                "give up; do not spew chips."
            )
            rec = ["k", "b"]
            sizing = "Check / give up."
    return frag, rec, sizing


def retrieve_skills(ctx, legal_actions: List[str], req: Optional[dict] = None) -> List[Tuple[str, str]]:
    """Return ordered (layer_label, text) fragments and populate ctx.recommended_actions.

    When `req` (the engine's decision_request dict) is supplied, the attack/defense
    budget system is computed and used to constrain the P4 recommendation.
    """
    fragments: List[Tuple[str, str]] = [("P1", P1_SYSTEM)]

    if ctx.street == "preflop":
        scenario = ctx.preflop_scenario or ""
        fragments.append(("P2", PREFLOP_GUIDANCE.get(scenario, PREFLOP_GUIDANCE[""])))
        eq = ctx.equity
        if ctx.facing_bet:
            rec = ["c", "b"] if eq > 0.62 else ["c", "f"]
        else:
            rec = ["b", "c"] if eq > 0.50 else ["c", "f"]
        note = "Preflop open 2.2-2.5 BB; 3-bet ~3x open; defend wide vs single raises."
        ctx.recommended_actions = [a for a in rec if a in legal_actions]
        ctx.viable_note = note
        ctx.budget_info = None
    else:
        hand_note = _hand_class_note(ctx)
        ctx.hand_class_note = hand_note
        fragments.append(("P3", build_p3_postflop(hand_note)))

        # Compute the attack/defense budget (requires the engine's req dict).
        budget_info = _compute_budget(ctx, req) if req is not None else None
        ctx.budget_info = budget_info

        frag_p4, rec_p4, note_p4 = select_targeted_strategy(ctx, budget_info=budget_info)
        fragments.append(("P4", frag_p4))
        if ctx.street == "river":
            frag_p5, rec_p5, note_p5 = river_guidance(ctx)
            fragments.append(("P5", frag_p5))
            rec = list(dict.fromkeys(rec_p4 + rec_p5))
            note = note_p4 + " | " + note_p5
        else:
            rec = rec_p4
            note = note_p4
        ctx.recommended_actions = [a for a in rec if a in legal_actions]
        ctx.viable_note = note

    return fragments
