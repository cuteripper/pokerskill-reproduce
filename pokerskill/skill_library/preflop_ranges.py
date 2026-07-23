PREFLOP_RANGES = {
    'btn_open': {
        'raise': [
            'AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88',
            'AKs', 'AQs', 'AJs', 'ATs', 'AKo', 'AQo',
            'A9s', 'A8s', 'A7s', 'A6s', 'A5s', 'A4s', 'A3s', 'A2s',
            'KQs', 'KJs', 'KTs', 'KQo',
            'QJs', 'QTs',
            'JTs', 'J9s',
            'T9s', 'T8s',
            '98s', '97s',
            '87s', '86s',
            '76s', '75s',
            '65s', '54s',
        ],
        'call': [],
        'fold': [],
    },
    'btn_3bet_defend': {
        'call': [
            'AA', 'KK', 'QQ', 'JJ', 'TT',
            'AKs', 'AQs', 'AJs', 'AKo', 'AQo',
        ],
        'raise': [
            'AA', 'KK', 'QQ', 'AKs', 'AKo',
        ],
        'fold': [],
    },
    'bb_defend': {
        'call': [
            'AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77',
            'AKs', 'AQs', 'AJs', 'ATs', 'AKo', 'AQo', 'AJo',
            'KQs', 'KJs', 'KTs', 'KQo', 'KJo',
            'QJs', 'QTs',
            'JTs',
        ],
        'raise': [
            'AA', 'KK', 'QQ', 'AKs', 'AQs', 'AKo',
        ],
        'fold': [],
    },
    'bb_3bet_defend': {
        'call': [
            'AA', 'KK', 'QQ', 'JJ', 'AKs', 'AKo',
        ],
        'raise': [
            'AA', 'KK', 'AKs',
        ],
        'fold': [],
    },
}


def get_preflop_range(position, scenario):
    """Get preflop range for given position and scenario."""
    key = f'{position.lower()}_{scenario}'
    return PREFLOP_RANGES.get(key, PREFLOP_RANGES.get('btn_open'))


def is_hand_in_range(hole_cards_str, range_list):
    """Check if hole cards are in a range."""
    hole_cards = hole_cards_str.upper()
    card1 = hole_cards[:2]
    card2 = hole_cards[2:]
    
    sorted_cards = ''.join(sorted([card1, card2], key=lambda x: (x[0], x[1])))
    
    for hand in range_list:
        if len(hand) == 2:
            rank1, rank2 = hand[0], hand[1]
            suited = rank1 == rank2 or len(hand) == 2
            if rank1 == card1[0] and rank2 == card2[0]:
                if suited:
                    if card1[1] == card2[1]:
                        return True
                else:
                    return True
    
    return False


def get_preflop_guidance(state):
    """Get preflop strategy guidance based on state."""
    position = state.get('hero_position', 'BTN')
    hole_cards = state.get('hero_hole_cards', '')
    action_history = state.get('action_history', [])
    
    if not action_history:
        scenario = 'open'
    else:
        actions = [a for a in action_history if a != '_']
        if len(actions) >= 2 and actions[-1][0] == 'b':
            scenario = '3bet_defend'
        else:
            scenario = 'defend'
    
    range_info = get_preflop_range(position, scenario)
    
    guidance = f"Position: {position}\n"
    guidance += f"Hole cards: {hole_cards}\n"
    guidance += f"Scenario: {scenario}\n\n"
    guidance += "Recommended strategy:\n"
    
    if range_info.get('raise'):
        guidance += f"- Raise: {len(range_info['raise'])} hands (premium pairs, suited aces, strong broadways)\n"
    
    if range_info.get('call'):
        guidance += f"- Call: {len(range_info['call'])} hands (medium pairs, offsuited broadways)\n"
    
    if range_info.get('fold'):
        guidance += f"- Fold: Weaker hands not in raise/call range\n"
    
    return guidance