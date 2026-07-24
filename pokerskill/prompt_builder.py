"""Build the 5-layer PokerSkill prompt as separate system/user prompts.
"""

from typing import List, Tuple
from .skills import retrieve_skills


def build_prompts(ctx, req: dict) -> Tuple[str, str]:
    legal = req["legal_actions"]
    fragments = retrieve_skills(ctx, legal, req=req)
    system = "\n\n".join(f"[{label}]\n{text}" for label, text in fragments)

    user_lines = [
        f"Street: {req['street']} | Your position: {req['hero_position']} | To act: {req['to_act_position']}",
        f"Pot: {req['pot']:.2f} BB | Your stack: {req['hero_stack']:.1f} BB | Villain stack: {req['villain_stack']:.1f} BB",
        f"Your hole cards: {req['hero_hole_cards']}",
        f"Board: {req['board_cards'] or '(none)'}",
        f"Legal actions: {', '.join(legal)}",
    ]
    if "b" in legal:
        user_lines.append(f"raise_min: {req['raise_min']:.2f} BB, raise_max: {req['raise_max']:.2f} BB")

    user_lines.append("")
    user_lines.append(ctx.brief())
    if ctx.recommended_actions:
        user_lines.append(f"Recommended priority order: {', '.join(ctx.recommended_actions)}")
    if ctx.viable_note:
        user_lines.append(f"Sizing/strategy note: {ctx.viable_note}")
    if ctx.hand_class_note:
        user_lines.append(f"Detailed hand class: {ctx.hand_class_note}")
    if ctx.budget_info is not None:
        rem = ctx.budget_info.get("remaining_budget", {})
        viable = ctx.budget_info.get("viable_actions", {})
        user_lines.append(
            f"Budget: attack {rem.get('attack', 0)}%, defense {rem.get('defense', 0)}% remaining"
        )
        # Surface any action the budget system explicitly disallowed.
        disallowed = [a for a, info in viable.items() if not info.get("allowed", True)]
        if disallowed:
            user_lines.append(f"Budget-disallowed actions: {', '.join(disallowed)}")
    user_lines.append("\nOutput your JSON decision now.")

    return system, "\n".join(user_lines)
