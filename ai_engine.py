import math

def clamp(x, a, b):
    return max(a, min(b, x))

def poisson_pmf(lmbda, k):
    return math.exp(-lmbda) * (lmbda ** k) / math.factorial(k)

def prob_to_odds(p, margin=0.06):
    # marge bookmaker simple
    p = clamp(p, 1e-6, 0.999999)
    p_book = clamp(p * (1.0 + margin), 1e-6, 0.999999)
    return round(1.0 / p_book, 2)

def build_xg(home, away, minute=0, hg=0, ag=0, live=False):
    home_adv = 0.12
    lh = (home["attack"] * (2.0 - away["defense"])) * home["tempo"] + home_adv
    la = (away["attack"] * (2.0 - home["defense"])) * away["tempo"]

    lh *= (1.0 + 0.08 * (home["form"] - 0.5))
    la *= (1.0 + 0.08 * (away["form"] - 0.5))

    lh = clamp(lh, 0.25, 3.2)
    la = clamp(la, 0.25, 3.2)

    if live:
        remaining = clamp((90 - minute) / 90, 0.08, 1.0)
        lh = lh * remaining + 0.18 * hg
        la = la * remaining + 0.18 * ag
        if hg < ag: lh *= 1.06
        if ag < hg: la *= 1.06
        lh = clamp(lh, 0.2, 3.0)
        la = clamp(la, 0.2, 3.0)

    return lh, la

def compute_markets(lh, la, max_goals=7):
    score = [[0.0]*(max_goals+1) for _ in range(max_goals+1)]
    for i in range(max_goals+1):
        pi = poisson_pmf(lh, i)
        for j in range(max_goals+1):
            score[i][j] = pi * poisson_pmf(la, j)

    p1 = sum(score[i][j] for i in range(max_goals+1) for j in range(max_goals+1) if i > j)
    px = sum(score[i][j] for i in range(max_goals+1) for j in range(max_goals+1) if i == j)
    p2 = sum(score[i][j] for i in range(max_goals+1) for j in range(max_goals+1) if i < j)

    over15 = sum(score[i][j] for i in range(max_goals+1) for j in range(max_goals+1) if (i+j) >= 2)
    under35 = sum(score[i][j] for i in range(max_goals+1) for j in range(max_goals+1) if (i+j) <= 3)
    btts = sum(score[i][j] for i in range(1, max_goals+1) for j in range(1, max_goals+1))

    best = (0, 0, 0.0)
    for i in range(max_goals+1):
        for j in range(max_goals+1):
            if score[i][j] > best[2]:
                best = (i, j, score[i][j])

    markets = {
        "1 (domicile)": p1,
        "X (nul)": px,
        "2 (extérieur)": p2,
        "Over 1.5": over15,
        "Under 3.5": under35,
        "BTTS (Oui)": btts,
    }

    best_key = max(markets, key=markets.get)
    best_p = markets[best_key]

    return {
        "markets": {k: round(v*100, 1) for k, v in markets.items()},
        "odds": {k: prob_to_odds(v) for k, v in markets.items()},
        "best_bet": best_key,
        "best_confidence": round(best_p*100, 1),
        "best_odds": prob_to_odds(best_p),
        "most_likely_score": f"{best[0]}-{best[1]}",
        "xg_home": round(lh, 2),
        "xg_away": round(la, 2),
    }

def predict(home_team, away_team, minute=0, hg=0, ag=0, live=False):
    lh, la = build_xg(home_team, away_team, minute=minute, hg=hg, ag=ag, live=live)
    return compute_markets(lh, la)
