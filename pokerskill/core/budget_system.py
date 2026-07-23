DEFAULT_BUDGETS = {
    'preflop': {
        'premium_pair': {'attack': 100, 'defense': 100},
        'medium_pair': {'attack': 80, 'defense': 90},
        'low_pair': {'attack': 50, 'defense': 70},
        'suited_ace_high': {'attack': 90, 'defense': 85},
        'suited_ace_mid': {'attack': 70, 'defense': 75},
        'suited_ace_low': {'attack': 50, 'defense': 60},
        'suited_kings': {'attack': 80, 'defense': 75},
        'suited_connectors': {'attack': 60, 'defense': 65},
        'offsuited_ace': {'attack': 60, 'defense': 65},
        'offsuited_kings': {'attack': 50, 'defense': 55},
        'offsuited_connectors': {'attack': 40, 'defense': 50},
        'offsuited_gappers': {'attack': 20, 'defense': 30},
    },
    'flop': {
        'top_pair': {'attack': 70, 'defense': 80},
        'overpair': {'attack': 85, 'defense': 90},
        'set': {'attack': 95, 'defense': 95},
        'trips': {'attack': 85, 'defense': 90},
        'two_pair': {'attack': 80, 'defense': 85},
        'flush': {'attack': 90, 'defense': 95},
        'straight': {'attack': 85, 'defense': 90},
        'flush_draw': {'attack': 50, 'defense': 60},
        'straight_draw': {'attack': 55, 'defense': 65},
        'gutshot': {'attack': 30, 'defense': 40},
        'ace_high': {'attack': 35, 'defense': 50},
        'king_high': {'attack': 25, 'defense': 40},
        'bluff_catcher': {'attack': 10, 'defense': 45},
        'air': {'attack': 15, 'defense': 20},
    },
    'turn': {
        'top_pair': {'attack': 60, 'defense': 70},
        'overpair': {'attack': 75, 'defense': 80},
        'set': {'attack': 90, 'defense': 95},
        'trips': {'attack': 75, 'defense': 85},
        'two_pair': {'attack': 70, 'defense': 75},
        'flush': {'attack': 85, 'defense': 95},
        'straight': {'attack': 80, 'defense': 85},
        'flush_draw': {'attack': 40, 'defense': 50},
        'straight_draw': {'attack': 45, 'defense': 55},
        'gutshot': {'attack': 20, 'defense': 30},
        'ace_high': {'attack': 25, 'defense': 40},
        'king_high': {'attack': 15, 'defense': 30},
        'bluff_catcher': {'attack': 5, 'defense': 35},
        'air': {'attack': 10, 'defense': 15},
    },
    'river': {
        'top_pair': {'attack': 40, 'defense': 55},
        'overpair': {'attack': 60, 'defense': 70},
        'set': {'attack': 80, 'defense': 90},
        'trips': {'attack': 65, 'defense': 75},
        'two_pair': {'attack': 55, 'defense': 65},
        'flush': {'attack': 75, 'defense': 90},
        'straight': {'attack': 70, 'defense': 80},
        'ace_high': {'attack': 15, 'defense': 30},
        'king_high': {'attack': 10, 'defense': 20},
        'bluff_catcher': {'attack': 0, 'defense': 25},
        'air': {'attack': 5, 'defense': 10},
    },
}


SPECIAL_BOARD_BUDGET_ADJUSTMENTS = {
    'monotone': {'attack_multiplier': 0.8, 'defense_multiplier': 1.2},
    'rainbow': {'attack_multiplier': 1.1, 'defense_multiplier': 0.9},
    'paired_board': {'attack_multiplier': 0.9, 'defense_multiplier': 1.1},
    'trips_board': {'attack_multiplier': 0.7, 'defense_multiplier': 1.3},
    'straight_board': {'attack_multiplier': 0.6, 'defense_multiplier': 1.4},
    'flush_board': {'attack_multiplier': 0.5, 'defense_multiplier': 1.5},
    'high_card_heavy': {'attack_multiplier': 1.1, 'defense_multiplier': 0.9},
    'low_card_heavy': {'attack_multiplier': 0.9, 'defense_multiplier': 1.1},
    'flush_draw': {'attack_multiplier': 0.85, 'defense_multiplier': 1.15},
    'oe_straight_draw': {'attack_multiplier': 0.85, 'defense_multiplier': 1.15},
}


POT_TYPE_ADJUSTMENTS = {
    '3bet_pot': {'attack_multiplier': 1.2, 'defense_multiplier': 0.8},
    '2bet_pot': {'attack_multiplier': 1.1, 'defense_multiplier': 0.9},
    'raised_pot': {'attack_multiplier': 1.05, 'defense_multiplier': 0.95},
    'multiway_pot': {'attack_multiplier': 0.9, 'defense_multiplier': 1.1},
}


BET_SIZE_PRESSURE_MAP = {
    0.25: 0.25,
    0.33: 0.33,
    0.50: 0.50,
    0.67: 0.60,
    0.75: 0.70,
    1.00: 1.00,
    1.50: 1.50,
    2.00: 2.00,
}


def calculate_budget(state, hand_analysis, board_analysis, action_line):
    """Calculate attack/defense budgets for current game state.
    
    Args:
        state: Game state dictionary
        hand_analysis: Result from hand_analyzer.analyze_hand()
        board_analysis: Result from board_analyzer.analyze_board()
        action_line: Result from action_line_recognizer.recognize_action_line()
    
    Returns:
        dict: Budget information with attack/defense values and viable actions
    """
    street = state.get('street', 'preflop')
    hand_class = hand_analysis.get('hand_class', 'unknown')
    special_boards = board_analysis.get('special_boards', [])
    pot_type = action_line.get('pot_type', 'checked_pot')
    stack_to_pot_ratio = action_line.get('stack_to_pot_ratio', 10)
    
    base_budget = get_base_budget(street, hand_class)
    
    adjusted_budget = apply_adjustments(
        base_budget, special_boards, pot_type, stack_to_pot_ratio
    )
    
    spent_budget = calculate_spent_budget(action_line)
    
    remaining_budget = {
        'attack': max(0, adjusted_budget['attack'] - spent_budget['attack']),
        'defense': max(0, adjusted_budget['defense'] - spent_budget['defense']),
    }
    
    viable_actions = calculate_viable_actions(
        state, remaining_budget, action_line
    )
    
    result = {
        'base_budget': base_budget,
        'adjusted_budget': adjusted_budget,
        'spent_budget': spent_budget,
        'remaining_budget': remaining_budget,
        'viable_actions': viable_actions,
        'hand_class': hand_class,
        'street': street,
    }
    
    return result


def get_base_budget(street, hand_class):
    """Get base budget for hand class on given street."""
    street_budgets = DEFAULT_BUDGETS.get(street, {})
    return street_budgets.get(hand_class, {'attack': 50, 'defense': 50})


def apply_adjustments(base_budget, special_boards, pot_type, stack_to_pot_ratio):
    """Apply adjustments for special boards, pot type, and SPR."""
    attack = base_budget['attack']
    defense = base_budget['defense']
    
    for board_type in special_boards:
        if board_type in SPECIAL_BOARD_BUDGET_ADJUSTMENTS:
            adj = SPECIAL_BOARD_BUDGET_ADJUSTMENTS[board_type]
            attack *= adj['attack_multiplier']
            defense *= adj['defense_multiplier']
    
    if pot_type in POT_TYPE_ADJUSTMENTS:
        adj = POT_TYPE_ADJUSTMENTS[pot_type]
        attack *= adj['attack_multiplier']
        defense *= adj['defense_multiplier']
    
    spr_multiplier = min(1.5, max(0.5, stack_to_pot_ratio / 10))
    attack *= spr_multiplier
    defense *= (2 - spr_multiplier)
    
    return {
        'attack': int(round(max(0, min(100, attack)))),
        'defense': int(round(max(0, min(100, defense)))),
    }


def calculate_spent_budget(action_line):
    """Calculate budget spent so far based on action history."""
    action_history = action_line.get('action_history', [])
    barrel_count = action_line.get('barrel_count', 0)
    raise_count = action_line.get('raise_count', 0)
    
    spent_attack = 0
    spent_defense = 0
    
    for action in action_history:
        if action.startswith('b'):
            try:
                amount = float(action[1:]) if len(action) > 1 else 0.5
                pressure = get_bet_pressure(amount)
                spent_attack += int(pressure * 30)
            except:
                spent_attack += 30
        elif action == 'c':
            spent_defense += 20
        elif action == 'k':
            spent_defense += 10
    
    spent_attack += barrel_count * 20
    spent_defense += raise_count * 15
    
    return {
        'attack': min(100, spent_attack),
        'defense': min(100, spent_defense),
    }


def get_bet_pressure(bet_amount):
    """Get pressure multiplier for a bet amount."""
    normalized_size = bet_amount
    
    for threshold, pressure in sorted(BET_SIZE_PRESSURE_MAP.items()):
        if normalized_size <= threshold:
            return pressure
    
    return 2.0


def calculate_viable_actions(state, remaining_budget, action_line):
    """Calculate viable actions based on remaining budget."""
    legal_actions = state.get('legal_actions', [])
    scenario = action_line.get('scenario', '')
    
    viable = {}
    
    if 'f' in legal_actions:
        viable['f'] = {'allowed': True, 'reason': 'Always allowed'}
    
    if 'k' in legal_actions:
        viable['k'] = {'allowed': True, 'reason': 'Always allowed'}
    
    if 'c' in legal_actions:
        if remaining_budget['defense'] >= 20:
            viable['c'] = {'allowed': True, 'reason': f'Defense budget {remaining_budget["defense"]}% >= 20%'}
        else:
            viable['c'] = {'allowed': False, 'reason': f'Defense budget {remaining_budget["defense"]}% < 20%'}
    
    if 'b' in legal_actions:
        if remaining_budget['attack'] >= 30:
            viable['b'] = {'allowed': True, 'reason': f'Attack budget {remaining_budget["attack"]}% >= 30%'}
        elif scenario in ['river_bluff_catch']:
            viable['b'] = {'allowed': False, 'reason': 'Raise not recommended in bluff catch scenario'}
        elif remaining_budget['attack'] >= 10:
            viable['b'] = {'allowed': True, 'reason': f'Attack budget {remaining_budget["attack"]}% >= 10% (weak bet)'}
        else:
            viable['b'] = {'allowed': False, 'reason': f'Attack budget {remaining_budget["attack"]}% < 10%'}
    
    return viable


def get_bet_size_suggestions(state, remaining_budget, action_line):
    """Get suggested bet sizes based on budget and scenario."""
    pot = state.get('pot', 2.5)
    scenario = action_line.get('scenario', '')
    hand_class = action_line.get('hand_class', '')
    
    suggestions = []
    
    if remaining_budget['attack'] >= 70:
        suggestions.append({'size': pot * 0.75, 'label': 'large', 'reason': 'Strong attack budget'})
        suggestions.append({'size': pot * 1.0, 'label': 'pot', 'reason': 'Strong attack budget'})
    
    if remaining_budget['attack'] >= 40:
        suggestions.append({'size': pot * 0.5, 'label': 'standard', 'reason': 'Moderate attack budget'})
    
    if remaining_budget['attack'] >= 20:
        suggestions.append({'size': pot * 0.33, 'label': 'small', 'reason': 'Conservative bet'})
    
    if scenario in ['river_bluff']:
        suggestions.append({'size': pot * 0.4, 'label': 'bluff', 'reason': 'River bluff sizing'})
        suggestions.append({'size': pot * 0.25, 'label': 'small_bluff', 'reason': 'Small river bluff'})
    
    if scenario in ['flop_cbet', 'turn_cbet']:
        suggestions.append({'size': pot * 0.67, 'label': 'cbet', 'reason': 'Standard continuation bet'})
    
    return suggestions