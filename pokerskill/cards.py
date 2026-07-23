"""Card representation and 7-card poker hand evaluator (pure Python).

Cards are 2-character strings: rank (2-9, T, J, Q, K, A) + suit (h, d, c, s).
"""

from itertools import combinations
import random

RANKS = "23456789TJQKA"
RANK_VAL = {r: i + 2 for i, r in enumerate(RANKS)}
SUITS = {"h", "d", "c", "s"}

CAT_HIGH = 0
CAT_PAIR = 1
CAT_TWO_PAIR = 2
CAT_TRIPS = 3
CAT_STRAIGHT = 4
CAT_FLUSH = 5
CAT_FULL_HOUSE = 6
CAT_QUADS = 7
CAT_STRAIGHT_FLUSH = 8


def make_deck():
    return [r + s for r in RANKS for s in SUITS]


def parse_card(card):
    if not isinstance(card, str) or len(card) != 2:
        raise ValueError(f"Invalid card: {card!r}")
    rank, suit = card[0], card[1]
    if rank not in RANK_VAL or suit not in SUITS:
        raise ValueError(f"Invalid card: {card!r}")
    return card


def card_rank(card):
    return RANK_VAL[card[0]]


def card_suit(card):
    return card[1]


def _straight_rank(ranks):
    uniq = sorted(set(ranks), reverse=True)
    for i in range(len(uniq) - 4):
        window = uniq[i : i + 5]
        if window[0] - window[4] == 4:
            return window[0]
    if set([14, 2, 3, 4, 5]).issubset(set(ranks)):
        return 5
    return None


def evaluate_hand(cards):
    if len(cards) < 5:
        raise ValueError("Need at least 5 cards to evaluate")
    if len(cards) == 5:
        return _score(sorted(cards, key=lambda c: -RANK_VAL[c[0]]))
    best = None
    for combo in combinations(cards, 5):
        score = _score(sorted(combo, key=lambda c: -RANK_VAL[c[0]]))
        if best is None or score > best:
            best = score
    return best


def _score(five):
    ranks = [RANK_VAL[c[0]] for c in five]
    suits = [c[1] for c in five]
    is_flush = len(set(suits)) == 1
    straight_high = _straight_rank(ranks) if len(set(ranks)) == 5 else None

    if is_flush and straight_high is not None:
        return (CAT_STRAIGHT_FLUSH, straight_high)

    counts = {}
    for r in ranks:
        counts[r] = counts.get(r, 0) + 1
    groups = sorted(counts.items(), key=lambda kv: (-kv[1], -kv[0]))

    if groups[0][1] == 4:
        return (CAT_QUADS, groups[0][0], groups[1][0])
    if groups[0][1] == 3 and groups[1][1] == 2:
        return (CAT_FULL_HOUSE, groups[0][0], groups[1][0])
    if is_flush:
        return (CAT_FLUSH,) + tuple(ranks)
    if straight_high is not None:
        return (CAT_STRAIGHT, straight_high)
    if groups[0][1] == 3:
        return (CAT_TRIPS, groups[0][0]) + tuple(r for r, c in groups[1:])
    if groups[0][1] == 2 and groups[1][1] == 2:
        hi, lo = groups[0][0], groups[1][0]
        if lo > hi:
            hi, lo = lo, hi
        return (CAT_TWO_PAIR, hi, lo, groups[2][0])
    if groups[0][1] == 2:
        return (CAT_PAIR, groups[0][0]) + tuple(r for r, c in groups[1:])
    return (CAT_HIGH,) + tuple(ranks)


def hand_name(score):
    names = {
        CAT_HIGH: "High Card",
        CAT_PAIR: "Pair",
        CAT_TWO_PAIR: "Two Pair",
        CAT_TRIPS: "Three of a Kind",
        CAT_STRAIGHT: "Straight",
        CAT_FLUSH: "Flush",
        CAT_FULL_HOUSE: "Full House",
        CAT_QUADS: "Four of a Kind",
        CAT_STRAIGHT_FLUSH: "Straight Flush",
    }
    return names.get(score[0], "?")


def best_hand_description(cards):
    return hand_name(evaluate_hand(cards))


def estimate_equity(hole, board, n_opponents=1, n_samples=200, rng=None):
    rng = rng or random
    deck = [c for c in make_deck() if c not in hole and c not in board]
    needed = 5 - len(board)
    wins = 0.0
    for _ in range(n_samples):
        sample = deck[:]
        rng.shuffle(sample)
        full_board = list(board) + sample[:needed]
        opp_holes = [tuple(sample[needed + 2 * i : needed + 2 * i + 2]) for i in range(n_opponents)]
        my_score = evaluate_hand(list(hole) + full_board)
        best_opp = None
        for oh in opp_holes:
            s = evaluate_hand(list(oh) + full_board)
            if best_opp is None or s > best_opp:
                best_opp = s
        if my_score > best_opp:
            wins += 1.0
        elif my_score == best_opp:
            wins += 1.0 / (n_opponents + 1)
    return wins / n_samples
