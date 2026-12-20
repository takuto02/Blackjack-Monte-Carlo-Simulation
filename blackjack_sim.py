import random
from collections import Counter

SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]
RANKS = ["2","3","4","5","6","7","8","9","10","J","Q","K","A"]

def build_deck():
    return [(r, s) for s in SUITS for r in RANKS]

def card_value(rank):
    if rank == "A": return 11
    if rank in ("J","Q","K"): return 10
    return int(rank)

def score_hand(hand):
    total = sum(card_value(r) for r, _ in hand)
    aces = sum(1 for r, _ in hand if r == "A")
    while total > 21 and aces > 0:
        total -= 10; aces -= 1
    return total

def is_soft(hand):
    hard = sum(1 if r == "A" else card_value(r) for r, _ in hand)
    return score_hand(hand) != hard

def basic_action(hand, up):
    t, soft = score_hand(hand), is_soft(hand)
    if soft and t <= 21:
        if t >= 19: return "S"
        if t == 18: return "D" if 3 <= up <= 6 else ("S" if up in (2,7,8) else "H")
        if t == 17: return "D" if 3 <= up <= 6 else "H"
        if t in (15,16): return "D" if 4 <= up <= 6 else "H"
        if t in (13,14): return "D" if 5 <= up <= 6 else "H"
        return "H"
    if t >= 17: return "S"
    if t >= 13: return "S" if up <= 6 else "H"
    if t == 12: return "S" if 4 <= up <= 6 else "H"
    if t == 11: return "D" if up != 11 else "H"
    if t == 10: return "D" if up <= 9 else "H"
    if t == 9: return "D" if 3 <= up <= 6 else "H"
    return "H"

def basic_split(hand, up):
    r = hand[0][0]
    if r in ("A","8"): return True
    if r in ("2","3","7"): return up <= 7
    if r == "6": return up <= 6
    if r == "9": return up not in (7,10,11)
    return False

def stand17_action(t):
    if t in (10,11): return "D"
    return "H" if t < 17 else "S"

def play_out(hand, deck, up, strategy):
    bet = 1
    while True:
        t = score_hand(hand)
        if t > 21: return hand, bet
        a = basic_action(hand, up) if strategy == "basic" else stand17_action(t)
        if a == "S": return hand, bet
        if a == "D" and len(hand) == 2:
            bet = 2; hand.append(deck.pop()); return hand, bet
        hand.append(deck.pop())

def play_hand(strategy="basic", split=False):
    deck = build_deck(); random.shuffle(deck)
    player = [deck.pop(), deck.pop()]
    dealer = [deck.pop(), deck.pop()]
    up = card_value(dealer[0][0])
    dbj, pbj = score_hand(dealer) == 21, score_hand(player) == 21
    if up in (10,11) and dbj:
        return (0, "push") if pbj else (-1, "dealer_blackjack")
    if pbj: return 1.5, "blackjack"
    if split and strategy == "basic" and player[0][0] == player[1][0] and basic_split(player, up):
        hands = [play_out([c, deck.pop()], deck, up, strategy) for c in player]
        while score_hand(dealer) < 17: dealer.append(deck.pop())
        dt, net = score_hand(dealer), 0
        for h, bet in hands:
            p = score_hand(h)
            if p > 21 or (dt <= 21 and p < dt): net -= bet
            elif dt > 21 or p > dt: net += bet
        return net, "split"
    hand, bet = play_out(player, deck, up, strategy)
    if score_hand(hand) > 21: return -bet, "bust"
    while score_hand(dealer) < 17: dealer.append(deck.pop())
    if score_hand(dealer) > 21: return bet, "dealer_bust"
    p, d = score_hand(hand), score_hand(dealer)
    if p > d: return bet, "win"
    if p < d: return -bet, "loss"
    return 0, "push"

import math
import matplotlib.pyplot as plt

N = 100_000
SEEDS = [42, 43]
STRATEGIES = [
    ("Stand on 17, no doubles", dict(strategy="stand17"), "tab:blue"),
    ("Basic strategy (3:2)", dict(strategy="basic"), "tab:orange"),
    ("Basic strategy with splits", dict(strategy="basic", split=True), "tab:green"),
]

def run_strategy(kwargs):
    run_means, amounts, running_all = [], [], []
    for seed in SEEDS:
        random.seed(seed)
        total, running = 0, []
        run_amounts = []
        for k in range(1, N + 1):
            amt = play_hand(**kwargs)[0]
            total += amt
            run_amounts.append(amt)
            running.append(total / k)
        run_means.append(total / N)
        amounts += run_amounts
        running_all.append(running)
    return run_means, amounts, running_all

def main():
    summary = {}
    fig, ax = plt.subplots(figsize=(10, 5))
    for label, kwargs, color in STRATEGIES:
        run_means, amounts, running_all = run_strategy(kwargs)
        M = len(amounts)
        mean = sum(amounts) / M
        sd = math.sqrt(sum((a - mean) ** 2 for a in amounts) / M)
        se = sd / math.sqrt(M)
        summary[label] = (mean, se, mean - 1.96 * se, mean + 1.96 * se, amounts)
        print(f"{label}: mean={mean:+.4f} se={se:.4f} "
              f"95% CI=[{mean - 1.96 * se:+.4f}, {mean + 1.96 * se:+.4f}]")
        for i, running in enumerate(running_all):
            ax.plot(range(1, N + 1), running, color=color, linewidth=0.7, alpha=0.6,
                    label=label if i == 0 else None)
        ax.axhline(mean, color=color, linestyle="--", linewidth=0.8)
    ax.axhline(0, color="gray", linewidth=0.5)
    ax.set_xscale("log"); ax.set_xlim(1, N); ax.set_ylim(-0.3, 0.3)
    ax.set_xlabel("Number of hands (log scale)")
    ax.set_ylabel("Average result per unit wagered")
    ax.set_title("Running average by strategy (two runs each, seeds 42 and 43)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/running_average.png", dpi=150)

    # Difference between splitting and basic strategy
    m_split, se_split = summary["Basic strategy with splits"][:2]
    m_basic, se_basic = summary["Basic strategy (3:2)"][:2]
    diff = m_split - m_basic
    se_diff = math.sqrt(se_split ** 2 + se_basic ** 2)
    print(f"Splitting effect: {diff:+.4f} se={se_diff:.4f} "
          f"95% CI=[{diff - 1.96 * se_diff:+.4f}, {diff + 1.96 * se_diff:+.4f}]")

    # Histogram for the split strategy
    from collections import Counter
    amounts = summary["Basic strategy with splits"][4]
    counts = Counter(amounts)
    values = sorted(counts)
    fig2, ax2 = plt.subplots(figsize=(9, 4))
    ax2.bar([str(v) for v in values], [counts[v] for v in values], edgecolor="black")
    ax2.set_xlabel("Result of one hand (per unit wagered)")
    ax2.set_ylabel("Number of hands")
    ax2.set_title("Distribution of individual hand results (basic strategy with splits)")
    fig2.tight_layout()
    fig2.savefig("figures/split_histogram.png", dpi=150)

if __name__ == "__main__":
    main()
