from .cards import (
    parse_cards, get_rank, get_suit, rank_value, 
    is_straight, is_flush, is_straight_flush, count_pairs,
    get_all_cards
)


HAND_CLASSES = [
    'royal_flush', 'straight_flush', 'four_of_a_kind', 'full_house',
    'flush', 'straight', 'three_of_a_kind', 'two_pair', 'one_pair',
    'top_pair', 'second_pair', 'third_pair', 'bottom_pair',
    'overpair', 'underpair',
    'top_two', 'second_two',
    'set', 'trips',
    'flush_draw', 'straight_draw', 'gutshot',
    'backdoor_draw', 'no_draw',
    'ace_high', 'king_high', 'queen_high', 'jack_high',
    'bluff_catcher', 'air',
]


def analyze_hand(hole_cards_str, board_str):
    """Analyze hand strength and return classification.
    
    Args:
        hole_cards_str: 4-character string like 'AhKd'
        board_str: Board cards string (0, 6, 8, or 10 characters)
    
    Returns:
        dict: Hand analysis results
    """
    hole_cards = parse_cards(hole_cards_str)
    board = parse_cards(board_str)
    
    all_cards = hole_cards + board
    num_board_cards = len(board)
    
    hand_category = classify_hand_category(hole_cards, board)
    hand_class = classify_hand_class(hole_cards, board)
    strength = estimate_strength(hole_cards, board)
    blockers = detect_blockers(hole_cards, board)
    draws = detect_draws(hole_cards, board)
    equity_estimate = estimate_equity(hole_cards, board)
    
    result = {
        'hole_cards': hole_cards_str,
        'board': board_str,
        'hand_category': hand_category,
        'hand_class': hand_class,
        'strength': strength,
        'equity_estimate': equity_estimate,
        'blockers': blockers,
        'draws': draws,
        'num_board_cards': num_board_cards,
        'is_paired': has_pair(hole_cards),
        'is_suited': is_suited(hole_cards),
        'has_ace': any(get_rank(c) == 'A' for c in hole_cards),
        'has_king': any(get_rank(c) == 'K' for c in hole_cards),
        'high_card': max([get_rank(c) for c in hole_cards], key=lambda r: rank_value(r)),
        'low_card': min([get_rank(c) for c in hole_cards], key=lambda r: rank_value(r)),
    }
    
    return result


def classify_hand_category(hole_cards, board):
    """Classify hand into poker hand ranking categories."""
    all_cards = hole_cards + board
    
    if len(all_cards) < 5:
        return 'incomplete'
    
    if is_straight_flush(all_cards):
        ranks = [get_rank(c) for c in all_cards]
        if set(['A', 'K', 'Q', 'J', 'T']).issubset(set(ranks)):
            return 'royal_flush'
        return 'straight_flush'
    
    _, _, quads = count_pairs(all_cards)
    if quads >= 1:
        return 'four_of_a_kind'
    
    pairs, trips, _ = count_pairs(all_cards)
    if trips >= 1 and pairs >= 2:
        return 'full_house'
    
    if is_flush(all_cards):
        return 'flush'
    
    if is_straight(all_cards):
        return 'straight'
    
    if trips >= 1:
        return 'three_of_a_kind'
    
    if pairs >= 2:
        return 'two_pair'
    
    if pairs >= 1:
        return 'one_pair'
    
    return 'high_card'


def classify_hand_class(hole_cards, board):
    """Classify hand into one of 23+ hand classes used by PokerSkill."""
    if not board:
        return classify_preflop_hand(hole_cards)
    
    all_cards = hole_cards + board
    board_ranks = set(get_rank(c) for c in board)
    hole_ranks = set(get_rank(c) for c in hole_cards)
    
    pairs, trips, quads = count_pairs(all_cards)
    
    if quads >= 1:
        return 'four_of_a_kind'
    
    if trips >= 1 and pairs >= 2:
        return 'full_house'
    
    if is_flush(all_cards):
        return 'flush'
    
    if is_straight(all_cards):
        return 'straight'
    
    if trips >= 1:
        hole_pair = has_pair(hole_cards)
        if hole_pair:
            return 'set'
        else:
            return 'trips'
    
    if pairs >= 2:
        return 'two_pair'
    
    if pairs >= 1:
        return classify_pair_hand(hole_cards, board)
    
    return classify_no_pair_hand(hole_cards, board)


def classify_preflop_hand(hole_cards):
    """Classify preflop hand."""
    ranks = sorted([get_rank(c) for c in hole_cards], key=lambda r: rank_value(r))
    is_paired = ranks[0] == ranks[1]
    is_suited = get_suit(hole_cards[0]) == get_suit(hole_cards[1])
    
    if is_paired:
        r = ranks[0]
        if r in ['A', 'K', 'Q', 'J']:
            return 'premium_pair'
        elif r in ['T', '9', '8']:
            return 'medium_pair'
        else:
            return 'low_pair'
    
    if is_suited:
        high, low = ranks
        if high == 'A':
            if rank_value(low) >= 8:
                return 'suited_ace_high'
            elif rank_value(low) >= 5:
                return 'suited_ace_mid'
            else:
                return 'suited_ace_low'
        elif high == 'K':
            return 'suited_kings'
        else:
            return 'suited_connectors'
    
    high, low = ranks
    gap = rank_value(high) - rank_value(low)
    if high == 'A':
        return 'offsuited_ace'
    elif high == 'K':
        return 'offsuited_kings'
    elif gap <= 2:
        return 'offsuited_connectors'
    else:
        return 'offsuited_gappers'


def classify_pair_hand(hole_cards, board):
    """Classify a pair hand based on board context."""
    all_cards = hole_cards + board
    all_ranks = [get_rank(c) for c in all_cards]
    board_ranks = [get_rank(c) for c in board]
    hole_ranks = [get_rank(c) for c in hole_cards]
    
    pair_rank = None
    rank_counts = {}
    for r in all_ranks:
        rank_counts[r] = rank_counts.get(r, 0) + 1
    
    for r, cnt in rank_counts.items():
        if cnt == 2:
            pair_rank = r
            break
    
    if not pair_rank:
        return 'one_pair'
    
    if has_pair(hole_cards):
        hole_rank = hole_ranks[0]
        if pair_rank == hole_rank:
            board_has_pair = any(r == hole_rank for r in board_ranks)
            if board_has_pair:
                return 'set'
            else:
                return 'overpair' if is_overpair(hole_cards, board) else 'one_pair'
    
    if pair_rank in board_ranks and pair_rank in hole_ranks:
        return 'top_pair' if is_top_pair(pair_rank, board) else 'second_pair'
    
    if pair_rank in board_ranks:
        return 'bottom_pair'
    
    return 'one_pair'


def classify_no_pair_hand(hole_cards, board):
    """Classify hands without pairs."""
    board_ranks = sorted([get_rank(c) for c in board], key=lambda r: rank_value(r))
    hole_ranks = sorted([get_rank(c) for c in hole_cards], key=lambda r: rank_value(r))
    
    all_ranks = sorted(set(board_ranks + hole_ranks), key=lambda r: rank_value(r))
    
    if len(board) >= 3:
        board_high = max(board_ranks, key=lambda r: rank_value(r))
        
        hole_high = max(hole_ranks, key=lambda r: rank_value(r))
        hole_low = min(hole_ranks, key=lambda r: rank_value(r))
        
        if hole_high == 'A':
            return 'ace_high'
        elif hole_high == 'K' and rank_value(board_high) < 12:
            return 'king_high'
        elif hole_high == 'Q' and rank_value(board_high) < 11:
            return 'queen_high'
        
        if rank_value(hole_high) >= rank_value(board_high):
            return 'top_overcard'
        
        if detect_flush_draw(hole_cards, board):
            return 'flush_draw'
        
        if detect_straight_draw(hole_cards, board):
            return 'straight_draw'
        
        if detect_gutshot(hole_cards, board):
            return 'gutshot'
    
    return 'bluff_catcher' if len(board) >= 5 else 'air'


def has_pair(cards):
    """Check if cards contain a pair."""
    if len(cards) < 2:
        return False
    return get_rank(cards[0]) == get_rank(cards[1])


def is_suited(cards):
    """Check if cards are suited."""
    if len(cards) < 2:
        return False
    return get_suit(cards[0]) == get_suit(cards[1])


def is_overpair(hole_cards, board):
    """Check if hole pair is overpair to board."""
    if not has_pair(hole_cards):
        return False
    hole_rank = get_rank(hole_cards[0])
    board_high = max([get_rank(c) for c in board], key=lambda r: rank_value(r))
    return rank_value(hole_rank) > rank_value(board_high)


def is_top_pair(pair_rank, board):
    """Check if pair is top pair on board."""
    board_high = max([get_rank(c) for c in board], key=lambda r: rank_value(r))
    return rank_value(pair_rank) >= rank_value(board_high)


def estimate_strength(hole_cards, board):
    """Estimate hand strength on a 0-100 scale."""
    category = classify_hand_category(hole_cards, board)
    
    strength_map = {
        'royal_flush': 100,
        'straight_flush': 98,
        'four_of_a_kind': 95,
        'full_house': 92,
        'flush': 85,
        'straight': 80,
        'three_of_a_kind': 75,
        'two_pair': 65,
        'one_pair': 50,
        'high_card': 30,
        'incomplete': 20,
    }
    
    base = strength_map.get(category, 30)
    
    if category == 'one_pair':
        hand_class = classify_hand_class(hole_cards, board)
        if hand_class == 'top_pair':
            base = 60
        elif hand_class == 'overpair':
            base = 70
        elif hand_class == 'set':
            base = 85
    
    return base


def estimate_equity(hole_cards, board):
    """Estimate hand equity vs random hand."""
    strength = estimate_strength(hole_cards, board)
    return min(95, max(5, strength * 0.9 + 5))


def detect_blockers(hole_cards, board):
    """Detect blockers in hole cards."""
    blockers = []
    hole_ranks = set(get_rank(c) for c in hole_cards)
    board_ranks = set(get_rank(c) for c in board)
    
    if 'A' in hole_ranks:
        blockers.append('ace_blocker')
    if 'K' in hole_ranks:
        blockers.append('king_blocker')
    
    return blockers


def detect_draws(hole_cards, board):
    """Detect draws in hand."""
    draws = []
    
    if detect_flush_draw(hole_cards, board):
        draws.append('flush_draw')
    if detect_straight_draw(hole_cards, board):
        draws.append('straight_draw')
    if detect_gutshot(hole_cards, board):
        draws.append('gutshot')
    if detect_backdoor_draw(hole_cards, board):
        draws.append('backdoor_draw')
    
    return draws


def detect_flush_draw(hole_cards, board):
    """Check for flush draw."""
    all_cards = hole_cards + board
    suits = [get_suit(c) for c in all_cards]
    suit_counts = {}
    for s in suits:
        suit_counts[s] = suit_counts.get(s, 0) + 1
    return max(suit_counts.values()) >= 4


def detect_straight_draw(hole_cards, board):
    """Check for open-ended straight draw."""
    all_cards = hole_cards + board
    ranks = sorted(set([get_rank(c) for c in all_cards]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    for i in range(len(values) - 3):
        window = values[i:i+4]
        if window[-1] - window[0] == 3:
            return True
    
    return False


def detect_gutshot(hole_cards, board):
    """Check for gutshot (gapped straight draw)."""
    all_cards = hole_cards + board
    ranks = sorted(set([get_rank(c) for c in all_cards]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    for i in range(len(values) - 3):
        window = values[i:i+4]
        total_gap = window[-1] - window[0]
        if total_gap == 4 and sum(window[j+1] - window[j] for j in range(3)) == 4:
            return True
    
    return False


def detect_backdoor_draw(hole_cards, board):
    """Check for backdoor draw."""
    if len(board) < 3:
        return False
    
    all_cards = hole_cards + board
    suits = [get_suit(c) for c in all_cards]
    suit_counts = {}
    for s in suits:
        suit_counts[s] = suit_counts.get(s, 0) + 1
    
    has_three_suited = any(cnt == 3 for cnt in suit_counts.values())
    
    ranks = sorted(set([get_rank(c) for c in all_cards]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    has_three_connected = False
    for i in range(len(values) - 2):
        window = values[i:i+3]
        if window[-1] - window[0] <= 3:
            has_three_connected = True
            break
    
    return has_three_suited or has_three_connected