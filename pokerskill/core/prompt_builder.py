from ..skill_library.preflop_ranges import get_preflop_guidance
from ..skill_library.postflop_skills import get_postflop_guidance


P1_SYSTEM_PROTOCOL = """You are a professional Heads-Up No-Limit Texas Hold'em poker player.
You must output ONLY a valid action in JSON format.
Valid actions:
- "f" for fold
- "k" for check
- "c" for call
- "b{amount}" for bet/raise (e.g., "b10" for a bet of 10 BB)

Your output MUST be a single JSON object with keys: "action" and optionally "reason".
Example: {"action": "b15", "reason": "Value bet with top pair on dry board"}

Consider pot odds, stack sizes, position, and board texture when making decisions.
Always play GTO (Game-Theoretic Optimal) strategy when possible."""


def build_prompt(state, hand_analysis, board_analysis, action_line, budget_info, use_skills=True):
    """Build the complete PokerSkill prompt.
    
    Args:
        state: Game state dictionary
        hand_analysis: Result from hand_analyzer.analyze_hand()
        board_analysis: Result from board_analyzer.analyze_board()
        action_line: Result from action_line_recognizer.recognize_action_line()
        budget_info: Result from budget_system.calculate_budget()
        use_skills: Whether to include skill layers (default: True)
    
    Returns:
        str: Complete prompt for LLM
    """
    prompt = ""
    
    prompt += build_p1_layer(state)
    
    if use_skills:
        if state.get('street') == 'preflop':
            prompt += build_p2_layer(state)
        else:
            prompt += build_p3_layer(state, hand_analysis, board_analysis, action_line)
            prompt += build_p4_layer(budget_info)
            if state.get('street') == 'river':
                prompt += build_p5_layer()
    
    prompt += build_game_state_section(state)
    prompt += build_action_section(action_line, budget_info)
    
    return prompt


def build_p1_layer(state):
    """Build P1 layer - System and Output Protocol."""
    return f"{P1_SYSTEM_PROTOCOL}\n\n"


def build_p2_layer(state):
    """Build P2 layer - Preflop Ranges."""
    guidance = get_preflop_guidance(state)
    return f"=== PRE-FLOP GUIDANCE ===\n{guidance}\n\n"


def build_p3_layer(state, hand_analysis, board_analysis, action_line):
    """Build P3 layer - Postflop Principles."""
    guidance = get_postflop_guidance(state, hand_analysis, board_analysis, action_line)
    return f"=== POST-FLOP GUIDANCE ===\n{guidance}\n\n"


def build_p4_layer(budget_info):
    """Build P4 layer - Attack/Defense Budget and Viable Actions."""
    remaining = budget_info.get('remaining_budget', {})
    viable = budget_info.get('viable_actions', {})
    
    section = "=== ACTION GUIDANCE ===\n"
    section += f"Remaining attack budget: {remaining.get('attack', 0)}%\n"
    section += f"Remaining defense budget: {remaining.get('defense', 0)}%\n\n"
    section += "Viable actions:\n"
    
    for action, info in viable.items():
        status = "ALLOWED" if info.get('allowed') else "NOT ALLOWED"
        section += f"- {action}: {status} ({info.get('reason', '')})\n"
    
    return section + "\n"


def build_p5_layer():
    """Build P5 layer - River Blocker Guidance."""
    return """=== RIVER SPECIFIC ===
On the river:
- Value bet hands that beat opponent's likely calling range
- Bluff with hands that block opponent's strong hands
- Call only when pot odds justify it
- Consider opponent's betting pattern for bluff-catching
\n"""


def build_game_state_section(state):
    """Build the game state section."""
    section = "=== GAME STATE ===\n"
    section += f"Street: {state.get('street', 'preflop')}\n"
    section += f"Position: {state.get('hero_position', 'BTN')}\n"
    section += f"Hole cards: {state.get('hero_hole_cards', '')}\n"
    section += f"Board: {state.get('board_cards', '')}\n"
    section += f"Pot: {state.get('pot', 0):.1f} BB\n"
    section += f"Hero stack: {state.get('hero_stack', 0):.1f} BB\n"
    section += f"Villain stack: {state.get('villain_stack', 0):.1f} BB\n"
    
    if state.get('raise_min') is not None:
        section += f"Raise min: {state.get('raise_min'):.1f} BB\n"
    if state.get('raise_max') is not None:
        section += f"Raise max: {state.get('raise_max'):.1f} BB\n"
    
    section += f"Legal actions: {', '.join(state.get('legal_actions', []))}\n"
    
    return section + "\n"


def build_action_section(action_line, budget_info):
    """Build the action history and recommendation section."""
    action_history = action_line.get('action_history', [])
    
    section = "=== ACTION HISTORY ===\n"
    if action_history:
        section += f"History: {' -> '.join(action_history)}\n"
    else:
        section += "History: (empty)\n"
    
    section += f"Scenario: {action_line.get('scenario', 'unknown')}\n"
    section += f"Pot type: {action_line.get('pot_type', 'unknown')}\n"
    section += f"SPR: {action_line.get('stack_to_pot_ratio', 0):.1f}\n"
    
    return section + "\n\n=== YOUR DECISION ==="


def build_baseline_prompt(state):
    """Build a baseline prompt without skills (default prompt)."""
    prompt = """You are a professional Heads-Up No-Limit Texas Hold'em poker player.
    
    Make the best decision based on the game state below.
    
    Output ONLY a valid action in JSON format:
    - "f" for fold
    - "k" for check
    - "c" for call  
    - "b{amount}" for bet/raise
    
    Example: {"action": "b10"}
    
    """
    
    prompt += build_game_state_section(state)
    prompt += "\n=== YOUR DECISION ==="
    
    return prompt