import sqlite3
import os
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(__file__), "prono_local.db")

TEAMS = [
    "PSG","OM","OL","AS Monaco","Lille","Rennes","Nice","Lens",
    "Real Madrid","Barcelona","Atletico","Sevilla","Valencia","Betis",
    "Man City","Liverpool","Arsenal","Chelsea","Tottenham","Newcastle",
    "Bayern","Dortmund","Leipzig","Leverkusen","Frankfurt","Stuttgart",
    "Inter","Milan","Juventus","Napoli","Roma","Lazio"
]

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS teams(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        attack REAL NOT NULL,
        defense REAL NOT NULL,
        tempo REAL NOT NULL,
        form REAL NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS matches(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        home_id INTEGER NOT NULL,
        away_id INTEGER NOT NULL,
        kickoff_ts INTEGER NOT NULL,
        status TEXT NOT NULL,
        minute INTEGER NOT NULL,
        home_goals INTEGER NOT NULL,
        away_goals INTEGER NOT NULL,
        last_tick_ts INTEGER NOT NULL,
        FOREIGN KEY(home_id) REFERENCES teams(id),
        FOREIGN KEY(away_id) REFERENCES teams(id)
    )
    """)

    con.commit()
    con.close()

def seed_teams_if_needed():
    con = connect()
    cur = con.cursor()

    c = cur.execute("SELECT COUNT(*) AS c FROM teams").fetchone()["c"]
    if c > 0:
        con.close()
        return

    random.seed(42)
    for t in TEAMS:
        attack = round(random.uniform(0.75, 1.35), 3)
        defense = round(random.uniform(0.75, 1.35), 3)
        tempo  = round(random.uniform(0.90, 1.15), 3)
        form   = round(random.uniform(0.30, 0.75), 3)
        cur.execute(
            "INSERT INTO teams(name, attack, defense, tempo, form) VALUES(?,?,?,?,?)",
            (t, attack, defense, tempo, form)
        )

    con.commit()
    con.close()

def seed_matches_if_needed():
    con = connect()
    cur = con.cursor()

    c = cur.execute("SELECT COUNT(*) AS c FROM matches").fetchone()["c"]
    if c > 0:
        con.close()
        return

    now = datetime.now()
    team_ids = [r["id"] for r in cur.execute("SELECT id FROM teams").fetchall()]
    random.shuffle(team_ids)

    def pick_pair():
        nonlocal team_ids
        if len(team_ids) < 2:
            team_ids = [r["id"] for r in cur.execute("SELECT id FROM teams").fetchall()]
            random.shuffle(team_ids)
        a = team_ids.pop()
        b = team_ids.pop()
        return a, b

    # 6 LIVE
    for _ in range(6):
        h, a = pick_pair()
        start = now - timedelta(minutes=random.randint(5, 70))
        kickoff_ts = int(start.timestamp())
        minute = int((now - start).total_seconds() // 60)
        cur.execute("""
            INSERT INTO matches(home_id, away_id, kickoff_ts, status, minute, home_goals, away_goals, last_tick_ts)
            VALUES(?,?,?,?,?,?,?,?)
        """, (h, a, kickoff_ts, "LIVE", minute, 0, 0, int(now.timestamp())))

    # 12 UPCOMING
    for _ in range(12):
        h, a = pick_pair()
        start = now + timedelta(minutes=random.randint(30, 360))
        kickoff_ts = int(start.timestamp())
        cur.execute("""
            INSERT INTO matches(home_id, away_id, kickoff_ts, status, minute, home_goals, away_goals, last_tick_ts)
            VALUES(?,?,?,?,?,?,?,?)
        """, (h, a, kickoff_ts, "UPCOMING", 0, 0, 0, int(now.timestamp())))

    con.commit()
    con.close()

def list_matches(status, limit=20):
    con = connect()
    cur = con.cursor()
    rows = cur.execute("""
        SELECT m.*, th.name AS home_name, ta.name AS away_name
        FROM matches m
        JOIN teams th ON th.id=m.home_id
        JOIN teams ta ON ta.id=m.away_id
        WHERE m.status=?
        ORDER BY m.kickoff_ts ASC
        LIMIT ?
    """, (status, limit)).fetchall()
    con.close()
    return [dict(r) for r in rows]

def get_match(match_id):
    con = connect()
    cur = con.cursor()
    r = cur.execute("""
        SELECT m.*, th.name AS home_name, ta.name AS away_name
        FROM matches m
        JOIN teams th ON th.id=m.home_id
        JOIN teams ta ON ta.id=m.away_id
        WHERE m.id=?
    """, (match_id,)).fetchone()
    con.close()
    return dict(r) if r else None

def get_team(team_id):
    con = connect()
    cur = con.cursor()
    r = cur.execute("SELECT * FROM teams WHERE id=?", (team_id,)).fetchone()
    con.close()
    return dict(r) if r else None

def update_match(match_id, **fields):
    con = connect()
    cur = con.cursor()
    keys = list(fields.keys())
    if not keys:
        con.close()
        return
    sets = ", ".join([f"{k}=?" for k in keys])
    vals = [fields[k] for k in keys]
    vals.append(match_id)
    cur.execute(f"UPDATE matches SET {sets} WHERE id=?", vals)
    con.commit()
    con.close()
