from .cards import (
    parse_cards, get_rank, get_suit, rank_value, 
    is_straight, is_flush, count_unique_ranks, count_pairs
)


def analyze_board(board_str):
    """Analyze board texture and return classification labels.
    
    Returns:
        dict: Contains board texture classification results
    """
    if not board_str:
        return {}
    
    board = parse_cards(board_str)
    num_cards = len(board)
    
    if num_cards < 3:
        return {}
    
    ranks = [get_rank(c) for c in board]
    suits = [get_suit(c) for c in board]
    unique_ranks = sorted(set(ranks), key=lambda r: rank_value(r))
    unique_suits = set(suits)
    
    pairs, trips, quads = count_pairs(board)
    is_con = is_connected(board)
    is_gappy_result = is_gappy(board)
    
    texture = classify_texture(board)
    special_boards = detect_special_boards(board)
    
    result = {
        'board_str': board_str,
        'num_cards': num_cards,
        'unique_ranks': len(unique_ranks),
        'unique_suits': len(unique_suits),
        'pairs': pairs,
        'trips': trips,
        'quads': quads,
        'connected': is_con,
        'gappy': is_gappy_result,
        'texture': texture,
        'special_boards': special_boards,
        'high_card': max(ranks, key=lambda r: rank_value(r)),
        'low_card': min(ranks, key=lambda r: rank_value(r)),
    }
    
    return result


def is_connected(board):
    """Check if board is connected."""
    if len(board) < 3:
        return False
    ranks = sorted(set([get_rank(c) for c in board]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    if len(values) >= 3:
        max_gap = max(values[i+1] - values[i] for i in range(len(values)-1))
        return max_gap <= 2
    
    return False


def is_gappy(board):
    """Check if board has gaps (non-connected)."""
    if len(board) < 3:
        return False
    return not is_connected(board)


def classify_texture(board):
    """Classify board texture as dry, semi-wet, or wet."""
    if len(board) < 3:
        return 'unknown'
    
    ranks = [get_rank(c) for c in board]
    suits = [get_suit(c) for c in board]
    
    unique_ranks = len(set(ranks))
    unique_suits = len(set(suits))
    
    flush_draw = any(suits.count(s) >= 3 for s in set(suits))
    straight_draw = has_straight_draw(board)
    has_pair = len(set(ranks)) < len(ranks)
    
    wet_count = 0
    if flush_draw:
        wet_count += 1
    if straight_draw:
        wet_count += 1
    if has_pair:
        wet_count += 1
    
    if wet_count >= 2:
        return 'wet'
    elif wet_count == 1:
        return 'semi_wet'
    else:
        return 'dry'


def has_straight_draw(board):
    """Check if board has a straight draw."""
    if len(board) < 3:
        return False
    
    ranks = sorted(set([get_rank(c) for c in board]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    for i in range(len(values) - 2):
        window = values[i:i+3]
        max_gap = max(window[j+1] - window[j] for j in range(2))
        if max_gap <= 2 and sum(window[j+1] - window[j] for j in range(2)) <= 3:
            return True
    
    if 'A' in ranks:
        low_ranks = [r for r in ranks if rank_value(r) <= 3]
        if len(low_ranks) >= 2:
            return True
    
    return False


def detect_special_boards(board):
    """Detect special board types."""
    if len(board) < 3:
        return []
    
    special = []
    ranks = [get_rank(c) for c in board]
    suits = [get_suit(c) for c in board]
    
    unique_suits = len(set(suits))
    unique_ranks = len(set(ranks))
    
    if unique_suits == 1:
        special.append('monotone')
    elif unique_suits == 3:
        special.append('rainbow')
    
    pairs, trips, quads = count_pairs(board)
    if trips >= 1:
        special.append('trips_board')
    elif pairs >= 2:
        special.append('double_pair_board')
    elif pairs == 1:
        special.append('paired_board')
    
    if is_straight(board):
        special.append('straight_board')
    if is_flush(board):
        special.append('flush_board')
    
    high_cards = [r for r in ranks if rank_value(r) >= 10]
    if len(high_cards) >= 3:
        special.append('high_card_heavy')
    elif len(high_cards) == 0:
        special.append('low_card_heavy')
    
    if has_flush_draw(board):
        special.append('flush_draw')
    
    if has_open_ended_straight_draw(board):
        special.append('oe_straight_draw')
    elif has_gapped_straight_draw(board):
        special.append('gapped_straight_draw')
    
    return special


def has_flush_draw(board):
    """Check if board has a flush draw (3 cards same suit)."""
    suits = [get_suit(c) for c in board]
    return any(suits.count(s) >= 3 for s in set(suits))


def has_open_ended_straight_draw(board):
    """Check for open-ended straight draw."""
    if len(board) < 4:
        return False
    
    ranks = sorted(set([get_rank(c) for c in board]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    for i in range(len(values) - 3):
        window = values[i:i+4]
        if window[-1] - window[0] == 3:
            return True
    
    if 'A' in [get_rank(c) for c in board]:
        low_values = sorted([rank_value(r) for r in ranks if rank_value(r) <= 4])
        if len(low_values) >= 3 and low_values[-1] - low_values[0] <= 3:
            return True
    
    return False


def has_gapped_straight_draw(board):
    """Check for gapped straight draw."""
    if len(board) < 4:
        return False
    
    ranks = sorted(set([get_rank(c) for c in board]), key=lambda r: rank_value(r))
    values = [rank_value(r) for r in ranks]
    
    for i in range(len(values) - 3):
        window = values[i:i+4]
        total_gap = window[-1] - window[0]
        if total_gap == 4 and sum(window[j+1] - window[j] for j in range(3)) == 4:
            return True
    
    return False