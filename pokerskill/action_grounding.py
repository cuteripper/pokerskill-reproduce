"""Action grounding: validate and clamp the LLM's (or policy's) chosen action.
"""

from typing import Optional, Tuple


def ground_action(parsed: dict, req: dict) -> Tuple[str, Optional[float]]:
    legal = req["legal_actions"]
    action = str(parsed.get("action", "")).strip().lower()
    amount = parsed.get("amount", None)

    if action not in legal:
        if "k" in legal:
            action = "k"
        elif "c" in legal:
            action = "c"
        elif "f" in legal:
            action = "f"
        else:
            action = legal[0]
        amount = None

    if action == "b":
        lo = req.get("raise_min")
        hi = req.get("raise_max")
        try:
            amt = float(amount) if amount is not None else lo
        except (TypeError, ValueError):
            amt = lo
        if lo is not None and amt < lo:
            amt = lo
        if hi is not None and amt > hi:
            amt = hi
        amount = amt
    else:
        amount = None

    return action, amount
