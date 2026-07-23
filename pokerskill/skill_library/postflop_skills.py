POSTFLOP_PRINCIPLES = {
    'general': [
        "Play aggressively with strong hands, passively with weak hands.",
        "Consider pot odds before calling bets.",
        "Bluff on dry boards, value bet on wet boards.",
        "Protect your range by mixing value bets and bluffs.",
        "Use bet sizing to control the pot size.",
        "Consider stack-to-pot ratio (SPR) for bet sizing.",
        "Don't overvalue weak draws on wet boards.",
        "Respect opponent's aggression on later streets.",
    ],
    'cbet': [
        "CBET (Continuation Bet) frequency: 60-70% on dry boards.",
        "CBET size: 60-75% of pot.",
        "Higher CBET frequency on boards that hit your range well.",
        "Lower CBET frequency on wet/connected boards.",
        "Mix value hands and bluffs in your CBET range.",
        "Consider checking back if board is too dangerous.",
    ],
    'check_raise': [
        "Check-raise for value with strong hands.",
        "Check-raise as bluff with good blockers.",
        "Check-raise size: 2-3x opponent's bet.",
        "Avoid check-raising on boards where opponent has many draws.",
        "Balance your check-raise range with both value and bluffs.",
    ],
    'draw_play': [
        "Semi-bluff with strong draws (flush/straight draws).",
        "Fold weak draws unless pot odds justify calling.",
        "Consider implied odds for draws.",
        "Don't chase draws without proper odds.",
        "Bet draws to build pot when you have equity.",
    ],
    'river': [
        "Value bet with hands that beat opponent's calling range.",
        "Bluff with hands that have good blockers.",
        "Check strong hands sometimes to induce bluffs.",
        "Consider opponent's betting range when calling.",
        "Small bet sizes are better for bluffs on river.",
        "Large bet sizes are better for value on river.",
    ],
}


HAND_CLASS_STRATEGIES = {
    'top_pair': {
        'flop': "Top pair is strong on flop. Can CBET for value or check to induce. Protect against draws.",
        'turn': "Top pair weakens on turn. Be cautious if board becomes wet. Consider checking.",
        'river': "Top pair is often a bluff catcher on river. Call small bets, fold to large bets.",
    },
    'overpair': {
        'flop': "Overpair is very strong. CBET aggressively. Consider check-raising for value.",
        'turn': "Overpair remains strong. Can barrel again. Watch for board texture changes.",
        'river': "Overpair is strong but vulnerable to straights/flushes. Value bet but be cautious.",
    },
    'set': {
        'flop': "Set is monster hand. Slow play or CBET to build pot. Check-raise for massive value.",
        'turn': "Set is still monster. Continue building pot. Be careful not to scare opponent.",
        'river': "Set is nearly unbeatable. Value bet large to maximize profit.",
    },
    'trips': {
        'flop': "Trips are strong. Similar to set but less disguised. CBET or check-raise.",
        'turn': "Trips remain strong. Continue betting for value.",
        'river': "Trips are strong on river. Value bet but beware of full houses.",
    },
    'two_pair': {
        'flop': "Two pair is strong. CBET for value. Can check-raise.",
        'turn': "Two pair is good but vulnerable. Continue betting or check.",
        'river': "Two pair is often good on river. Value bet but watch for straights.",
    },
    'flush_draw': {
        'flop': "Flush draw has good equity. Semi-bluff with it. Call bets with good odds.",
        'turn': "Flush draw improves or misses. If missed, consider giving up.",
        'river': "Flush draw either hits or misses. If hit, value bet. If missed, fold.",
    },
    'straight_draw': {
        'flop': "Straight draw has good equity. Semi-bluff or call.",
        'turn': "Straight draw improves or misses. Adjust accordingly.",
        'river': "Straight draw either hits or misses. Value bet if hit.",
    },
    'ace_high': {
        'flop': "Ace high is weak. Fold to aggression unless you have good pot odds.",
        'turn': "Ace high is weak. Fold to most bets.",
        'river': "Ace high is a bluff catcher. Call small bets only.",
    },
    'bluff_catcher': {
        'flop': "Bluff catcher. Call small bets, fold to large bets.",
        'turn': "Bluff catcher. Be cautious, fold to aggression.",
        'river': "Bluff catcher. Call only if bet size is small.",
    },
}


BOARD_TEXTURE_STRATEGIES = {
    'dry': {
        'description': "Board with no draws (e.g., Ks7d3c)",
        'strategy': "Aggressive betting is good. CBET frequency should be high. Bluffing is effective.",
    },
    'semi_wet': {
        'description': "Board with one type of draw (e.g., Ks7s3c - flush draw)",
        'strategy': "Moderate aggression. Watch for draws. Consider checking some hands.",
    },
    'wet': {
        'description': "Board with multiple draws (e.g., KsQsJs - straight+flush draw)",
        'strategy': "Conservative play. Check more often. Avoid bluffing. Protect strong hands.",
    },
    'monotone': {
        'description': "All cards same suit",
        'strategy': "Very cautious. Flush is possible. Check more, bet less.",
    },
    'rainbow': {
        'description': "All cards different suits",
        'strategy': "Aggressive. No flush draws. Good for bluffing.",
    },
    'paired': {
        'description': "Board has a pair",
        'strategy': "Watch for full houses. Be careful with overpairs.",
    },
    'connected': {
        'description': "Board has consecutive cards",
        'strategy': "Watch for straights. Lower CBET frequency.",
    },
}


def get_postflop_principles(scenario):
    """Get postflop principles for a given scenario."""
    if scenario in POSTFLOP_PRINCIPLES:
        return POSTFLOP_PRINCIPLES[scenario]
    return POSTFLOP_PRINCIPLES['general']


def get_hand_strategy(hand_class, street):
    """Get strategy for specific hand class and street."""
    if hand_class in HAND_CLASS_STRATEGIES:
        return HAND_CLASS_STRATEGIES[hand_class].get(street, HAND_CLASS_STRATEGIES[hand_class].get('flop', ''))
    return ""


def get_board_strategy(texture):
    """Get strategy for board texture."""
    if texture in BOARD_TEXTURE_STRATEGIES:
        return BOARD_TEXTURE_STRATEGIES[texture]
    return BOARD_TEXTURE_STRATEGIES.get('dry', {})


def get_postflop_guidance(state, hand_analysis, board_analysis, action_line):
    """Get comprehensive postflop guidance."""
    street = state.get('street', 'flop')
    hand_class = hand_analysis.get('hand_class', '')
    texture = board_analysis.get('texture', 'dry')
    scenario = action_line.get('scenario', '')
    
    guidance = f"Street: {street}\n"
    guidance += f"Hand class: {hand_class}\n"
    guidance += f"Board texture: {texture}\n"
    guidance += f"Scenario: {scenario}\n\n"
    
    hand_strategy = get_hand_strategy(hand_class, street)
    if hand_strategy:
        guidance += f"Hand-specific strategy:\n{hand_strategy}\n\n"
    
    board_strategy = get_board_strategy(texture)
    if board_strategy:
        guidance += f"Board texture strategy:\n"
        guidance += f"- Description: {board_strategy.get('description', '')}\n"
        guidance += f"- Strategy: {board_strategy.get('strategy', '')}\n\n"
    
    principles = get_postflop_principles(scenario)
    if principles:
        guidance += "General principles:\n"
        for i, principle in enumerate(principles[:5], 1):
            guidance += f"{i}. {principle}\n"
    
    return guidance