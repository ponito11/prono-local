import time
import random
from db import list_matches, get_team, update_match

def tick_live_once():
    live = list_matches("LIVE", limit=50)
    now_ts = int(time.time())

    for m in live:
        last = m["last_tick_ts"]
        dt = max(0, now_ts - last)
        if dt < 5:
            continue

        minute = m["minute"]
        hg = m["home_goals"]
        ag = m["away_goals"]

        minute += max(1, dt // 10)
        minute = min(minute, 90)

        home = get_team(m["home_id"])
        away = get_team(m["away_id"])

        p_home_goal = 0.010 * home["attack"] * (2.0 - away["defense"]) * home["tempo"]
        p_away_goal = 0.010 * away["attack"] * (2.0 - home["defense"]) * away["tempo"]

        p_home_goal *= (1.0 + 0.15*(home["form"]-0.5))
        p_away_goal *= (1.0 + 0.15*(away["form"]-0.5))

        late = 1.0 + (minute/90)*0.25
        p_home_goal *= late
        p_away_goal *= late

        if random.random() < p_home_goal:
            hg += 1
        if random.random() < p_away_goal:
            ag += 1

        status = "LIVE"
        if minute >= 90:
            status = "FT"

        update_match(
            m["id"],
            minute=int(minute),
            home_goals=int(hg),
            away_goals=int(ag),
            status=status,
            last_tick_ts=now_ts
        )
