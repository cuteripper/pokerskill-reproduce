"""Lightweight card helpers used by hand_analyzer / board_analyzer.

These are kept separate from the top-level pokerskill.cards (which provides the
7-card evaluator and Monte-Carlo equity) because the 23+ class hand classifier
uses a different, rank/suit-oriented API.
"""

RANKS = "23456789TJQKA"
SUITS = "cdhs"


def rank_value(rank_char: str) -> int:
    return RANKS.index(rank_char.upper())


def get_rank(card_char: str) -> str:
    return card_char[0].upper()


def get_suit(card_char: str) -> str:
    return card_char[1].lower()


def parse_cards(cards_str: str) -> list:
    if not cards_str:
        return []
    cards = []
    for i in range(0, len(cards_str), 2):
        rank = cards_str[i].upper()
        suit = cards_str[i + 1].lower()
        if rank in RANKS and suit in SUITS:
            cards.append((rank, suit))
    return cards


def card_str(card_tuple: tuple) -> str:
    return f"{card_tuple[0]}{card_tuple[1]}"


def get_all_cards(cards: list) -> list:
    return cards


def get_all_ranks(cards: list) -> list:
    return [c[0] for c in cards]


def get_all_suits(cards: list) -> list:
    return [c[1] for c in cards]


def is_straight(cards: list) -> bool:
    if len(cards) < 5:
        return False
    values = sorted([rank_value(c[0]) for c in cards])
    for i in range(len(values) - 4):
        if values[i + 4] - values[i] == 4:
            return True
    low_values = [0 if v == 12 else v for v in values]
    low_values.sort()
    for i in range(len(low_values) - 4):
        if low_values[i + 4] - low_values[i] == 4:
            return True
    return False


def is_flush(cards: list) -> bool:
    if len(cards) < 5:
        return False
    suit_counts = {}
    for _, suit in cards:
        suit_counts[suit] = suit_counts.get(suit, 0) + 1
    return max(suit_counts.values()) >= 5


def is_straight_flush(cards: list) -> bool:
    if len(cards) < 5:
        return False
    return is_straight(cards) and is_flush(cards)


def count_pairs(cards: list) -> tuple:
    rank_counts = {}
    for rank, _ in cards:
        rank_counts[rank] = rank_counts.get(rank, 0) + 1
    pairs = sum(1 for v in rank_counts.values() if v == 2)
    trips = sum(1 for v in rank_counts.values() if v == 3)
    quads = sum(1 for v in rank_counts.values() if v == 4)
    return pairs, trips, quads


def count_unique_ranks(cards: list) -> int:
    return len(set(get_all_ranks(cards)))
