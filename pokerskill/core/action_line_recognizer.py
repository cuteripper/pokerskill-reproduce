ACTION_LINE_SCENARIOS = [
    'preflop_raise', 'preflop_call', 'preflop_limp',
    'flop_cbet', 'flop_check', 'flop_raise', 'flop_call',
    'turn_cbet', 'turn_check', 'turn_raise', 'turn_call',
    'river_cbet', 'river_check', 'river_raise', 'river_call',
    '3bet', '4bet', '5bet',
    'donk_bet', 'float',
    'barrel', 'double_barrel', 'triple_barrel',
    'check_raise', 'check_call',
    'cold_call', 'cold_3bet',
    'bluff_catch', 'bluff',
]


def recognize_action_line(state):
    """Recognize the action-line scenario from game state.
    
    Args:
        state: Game state dictionary with action_history, street, position, etc.
    
    Returns:
        dict: Action-line recognition results
    """
    action_history = state.get('action_history', [])
    street = state.get('street', 'preflop')
    position = state.get('hero_position', 'BTN')
    legal_actions = state.get('legal_actions', [])
    
    scenario = classify_scenario(action_history, street, position)
    aggressor = identify_aggressor(action_history)
    last_aggressive_action = get_last_aggressive_action(action_history)
    barrel_count = count_barrels(action_history)
    raise_count = count_raises(action_history)
    call_count = count_calls(action_history)
    check_count = count_checks(action_history)
    fold_count = count_folds(action_history)
    
    is_hero_aggressor = aggressor == position if aggressor else False
    is_hero_to_act = is_hero_turn(action_history, position)
    
    pot_type = classify_pot_type(action_history, street)
    stack_to_pot_ratio = calculate_stack_to_pot_ratio(state)
    betting_pressure = calculate_betting_pressure(action_history, state)
    
    result = {
        'scenario': scenario,
        'aggressor': aggressor,
        'last_aggressive_action': last_aggressive_action,
        'barrel_count': barrel_count,
        'raise_count': raise_count,
        'call_count': call_count,
        'check_count': check_count,
        'fold_count': fold_count,
        'is_hero_aggressor': is_hero_aggressor,
        'is_hero_to_act': is_hero_to_act,
        'pot_type': pot_type,
        'stack_to_pot_ratio': stack_to_pot_ratio,
        'betting_pressure': betting_pressure,
        'action_history': action_history,
        'street': street,
        'position': position,
    }
    
    return result


def classify_scenario(action_history, street, position):
    """Classify the action-line scenario."""
    if street == 'preflop':
        return classify_preflop_scenario(action_history, position)
    
    elif street == 'flop':
        return classify_postflop_scenario(action_history, 'flop', position)
    
    elif street == 'turn':
        return classify_postflop_scenario(action_history, 'turn', position)
    
    elif street == 'river':
        return classify_river_scenario(action_history, position)
    
    return 'unknown'


def classify_preflop_scenario(action_history, position):
    """Classify preflop action scenarios."""
    if not action_history:
        if position == 'BTN':
            return 'preflop_open'
        else:
            return 'preflop_defend'
    
    actions = [a for a in action_history if a != '_']
    
    if not actions:
        return 'preflop_open'
    
    last_action = actions[-1]
    last_action_type = parse_action(last_action)[0]
    
    if last_action_type == 'b':
        if len(actions) == 1:
            return 'preflop_raise'
        elif len(actions) == 2:
            return 'preflop_call'
        elif len(actions) >= 3:
            return '3bet' if len(actions) == 3 else '4bet'
    
    elif last_action_type == 'c':
        if len(actions) == 1:
            return 'preflop_limp'
        else:
            return 'preflop_call'
    
    return 'preflop_unknown'


def classify_postflop_scenario(action_history, street, position):
    """Classify flop/turn action scenarios."""
    actions = [a for a in action_history if a != '_']
    
    if not actions:
        return f'{street}_check'
    
    street_actions = get_street_actions(action_history, street)
    
    if not street_actions:
        return f'{street}_check'
    
    first_street_action = street_actions[0]
    first_action_type = parse_action(first_street_action)[0]
    
    if first_action_type == 'b':
        if is_hero_action(first_street_action, position, action_history):
            return f'{street}_cbet'
        else:
            return f'{street}_donk'
    
    elif first_action_type == 'k':
        later_actions = street_actions[1:]
        for action in later_actions:
            action_type = parse_action(action)[0]
            if action_type == 'b':
                if is_hero_action(action, position, action_history):
                    return f'{street}_check_raise'
                else:
                    return f'{street}_float'
        return f'{street}_check_call'
    
    return f'{street}_unknown'


def classify_river_scenario(action_history, position):
    """Classify river action scenarios."""
    river_actions = get_street_actions(action_history, 'river')
    
    if not river_actions:
        return 'river_check'
    
    last_action = river_actions[-1]
    last_action_type = parse_action(last_action)[0]
    
    if last_action_type == 'b':
        if is_hero_action(last_action, position, action_history):
            return 'river_bluff' if is_bluff_scenario(action_history, position) else 'river_value_bet'
        else:
            return 'river_bluff_catch'
    
    elif last_action_type == 'c':
        return 'river_call'
    
    return 'river_unknown'


def get_street_actions(action_history, street):
    """Extract actions for a specific street."""
    streets_order = ['preflop', 'flop', 'turn', 'river']
    street_index = streets_order.index(street)
    
    actions = []
    street_count = 0
    
    for action in action_history:
        if action == '_':
            street_count += 1
            if street_count > street_index:
                break
            continue
        
        if street_count == street_index:
            actions.append(action)
    
    return actions


def parse_action(action_str):
    """Parse action string like 'b2.5' -> ('b', 2.5)."""
    if action_str[0] in ['f', 'k', 'c']:
        return action_str[0], None
    elif action_str[0] == 'b':
        return 'b', float(action_str[1:]) if len(action_str) > 1 else None
    return action_str[0], None


def identify_aggressor(action_history):
    """Identify who is the aggressor based on action history."""
    actions = [a for a in action_history if a != '_']
    
    if not actions:
        return None
    
    for action in reversed(actions):
        action_type = parse_action(action)[0]
        if action_type == 'b':
            return 'BTN' if len(actions) % 2 == 1 else 'BB'
    
    return None


def get_last_aggressive_action(action_history):
    """Get the last aggressive action (bet/raise)."""
    actions = [a for a in action_history if a != '_']
    
    for action in reversed(actions):
        action_type = parse_action(action)[0]
        if action_type == 'b':
            return action
    
    return None


def count_barrels(action_history):
    """Count the number of barrels (continuation bets)."""
    barrel_count = 0
    streets_order = ['preflop', 'flop', 'turn', 'river']
    
    for street in streets_order:
        street_actions = get_street_actions(action_history, street)
        if street_actions:
            first_action_type = parse_action(street_actions[0])[0]
            if first_action_type == 'b':
                barrel_count += 1
    
    return barrel_count


def count_raises(action_history):
    """Count the number of raises."""
    actions = [a for a in action_history if a != '_']
    return sum(1 for a in actions if parse_action(a)[0] == 'b')


def count_calls(action_history):
    """Count the number of calls."""
    actions = [a for a in action_history if a != '_']
    return sum(1 for a in actions if parse_action(a)[0] == 'c')


def count_checks(action_history):
    """Count the number of checks."""
    actions = [a for a in action_history if a != '_']
    return sum(1 for a in actions if parse_action(a)[0] == 'k')


def count_folds(action_history):
    """Count the number of folds."""
    actions = [a for a in action_history if a != '_']
    return sum(1 for a in actions if parse_action(a)[0] == 'f')


def is_hero_action(action, position, action_history):
    """Determine if an action was made by the hero."""
    actions = [a for a in action_history if a != '_']
    
    if action not in actions:
        return False
    
    index = actions.index(action)
    
    if position == 'BTN':
        return index % 2 == 0
    else:
        return index % 2 == 1


def is_hero_turn(action_history, position):
    """Determine if it's the hero's turn to act."""
    actions = [a for a in action_history if a != '_']
    
    if position == 'BTN':
        return len(actions) % 2 == 0
    else:
        return len(actions) % 2 == 1


def classify_pot_type(action_history, street):
    """Classify pot type based on action history."""
    raise_count = count_raises(action_history)
    call_count = count_calls(action_history)
    
    if raise_count >= 3:
        return '3bet_pot'
    elif raise_count == 2:
        return '2bet_pot'
    elif raise_count == 1 and call_count >= 1:
        return 'raised_pot'
    elif call_count >= 2:
        return 'multiway_pot'
    else:
        return 'uncalled_bet' if raise_count == 1 else 'checked_pot'


def calculate_stack_to_pot_ratio(state):
    """Calculate stack-to-pot ratio (SPR)."""
    hero_stack = state.get('hero_stack', 199.0)
    pot = state.get('pot', 2.5)
    
    if pot <= 0:
        return float('inf')
    
    return hero_stack / pot


def calculate_betting_pressure(action_history, state):
    """Calculate cumulative betting pressure."""
    actions = [a for a in action_history if a != '_']
    total_bets = 0.0
    pot = state.get('pot', 2.5)
    
    for action in actions:
        action_type, amount = parse_action(action)
        if action_type == 'b' and amount:
            total_bets += amount
    
    if pot <= 0:
        return 0.0
    
    return total_bets / pot


def is_bluff_scenario(action_history, position):
    """Determine if current scenario is likely a bluff."""
    river_actions = get_street_actions(action_history, 'river')
    
    if not river_actions:
        return False
    
    if len(river_actions) == 1 and river_actions[0][0] == 'b':
        return True
    
    return False