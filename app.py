from flask import Flask, render_template, jsonify
from db import init_db, seed_teams_if_needed, seed_matches_if_needed, list_matches, get_match, get_team
from simulate import tick_live_once
from ai_engine import predict

app = Flask(__name__)

@app.route("/")
def home():
    tick_live_once()
    live = list_matches("LIVE", limit=8)
    upcoming = list_matches("UPCOMING", limit=16)
    return render_template("index.html", live_matches=live, upcoming_matches=upcoming)

@app.route("/refresh")
def refresh():
    tick_live_once()
    live = list_matches("LIVE", limit=8)
    upcoming = list_matches("UPCOMING", limit=16)
    return jsonify({"live": live, "upcoming": upcoming})

@app.route("/predict/<int:match_id>")
def predict_route(match_id):
    m = get_match(match_id)
    if not m:
        return jsonify({"error": "Match introuvable"})

    home = get_team(m["home_id"])
    away = get_team(m["away_id"])

    is_live = (m["status"] == "LIVE")
    result = predict(home, away, minute=m["minute"], hg=m["home_goals"], ag=m["away_goals"], live=is_live)

    result["match"] = f'{m["home_name"]} vs {m["away_name"]}'
    result["status"] = m["status"]
    result["minute"] = m["minute"]
    result["score"] = f'{m["home_goals"]}-{m["away_goals"]}'

    return jsonify(result)

if __name__ == "__main__":
    init_db()
    seed_teams_if_needed()
    seed_matches_if_needed()
    app.run(debug=True)
