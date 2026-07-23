import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pokerskill.cards import evaluate_hand, hand_name, estimate_equity
from pokerskill.engine import Hand, play_hand


def test_hand_evaluator():
    assert evaluate_hand(["Th", "Jh", "Qh", "Kh", "Ah", "2c", "3d"]) > evaluate_hand(["Ah", "Ad", "Ac", "As", "Kh", "2c", "3d"])
    assert evaluate_hand(["Ah", "Ad", "Ac", "As", "Kh", "2c", "3d"]) > evaluate_hand(["Ah", "Ad", "Ac", "Kh", "Kd", "2c", "3d"])
    assert evaluate_hand(["Ah", "Ad", "Ac", "Kh", "Kd", "2c", "3d"]) > evaluate_hand(["Ah", "Th", "2h", "9h", "5h", "3d", "4c"])
    wheel = evaluate_hand(["Ah", "2d", "3c", "4s", "5h", "Kh", "Qd"])
    assert wheel[0] == 4
    assert wheel[1] == 5
    assert evaluate_hand(["Ah", "Th", "2h", "9h", "5h", "3d", "4c"])[0] == 5
    print("OK hand evaluator")


def test_showdown_payout_conservation():
    rng = random.Random(123)
    def rand_policy(hand, is_hero):
        import random as r
        state = hand.decision_request()
        a = r.Random(state["hand_id"] + (0 if is_hero else 1000)).choice(state["legal_actions"])
        amt = None
        if a == "b":
            lo = state["raise_min"]; hi = state["raise_max"]
            amt = lo if hi is None else lo + (hi - lo) * 0.5
        return a, amt

    worst = 0.0
    for i in range(500):
        _, hand = play_hand(rand_policy, rand_policy, rng, hero_seat=i % 2, hand_id=i)
        s = hand.net_for_seat(0) + hand.net_for_seat(1)
        worst = max(worst, abs(s))
    assert worst < 1e-6, f"zero-sum violated, max|sum|={worst}"
    rng2 = random.Random(123)
    nets = [play_hand(rand_policy, rand_policy, rng2, hero_seat=i % 2, hand_id=i)[0]
            for i in range(4000)]
    mean = sum(nets) / len(nets)
    import statistics
    bound = 4 * statistics.pstdev(nets) / (len(nets) ** 0.5)
    assert abs(mean) < bound, f"aggregate bias {mean} exceeds {bound}"
    print(f"OK zero-sum (max|sum|={worst:.2e}); aggregate mean={mean:.3f} within {bound:.2f}")


def test_equity_sanity():
    rng = random.Random(1)
    eq = estimate_equity(["Ah", "Ad"], [], n_samples=400, rng=rng)
    assert eq > 0.80, f"AA equity too low: {eq}"
    eq2 = estimate_equity(["7h", "2d"], [], n_samples=400, rng=rng)
    assert 0.28 < eq2 < 0.42, f"72o equity unexpected: {eq2}"
    print(f"OK equity sanity (AA={eq:.3f}, 72o={eq2:.3f})")


def test_raise_action_propagation():
    """Verify that a raise changes the street_to_match correctly."""
    rng = random.Random(7)
    hand = Hand(rng, hero_seat=0)
    hand.apply("b", 2.3)
    assert hand.bet_to == 2.3
    assert hand.to_act == 1  # BB to act
    print("OK raise propagation")


if __name__ == "__main__":
    test_hand_evaluator()
    test_showdown_payout_conservation()
    test_equity_sanity()
    test_raise_action_propagation()
    print("ALL ENGINE TESTS PASSED")
