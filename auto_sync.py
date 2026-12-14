import os
import requests
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].strip().rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()
ODDS_API_KEY = os.environ["ODDS_API_KEY"].strip()

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# 1. AUTO-IMPORT UPCOMING PRO FIGHTS
events_url = "https://api." + "the-odds-api.com" + "/v4/sports/boxing_boxing/events"
res_events = requests.get(events_url, params={"apiKey": ODDS_API_KEY}, timeout=15)

if res_events.status_code == 200:
    existing = supabase.table("fights").select("id").execute().data or []
    existing_ids = {f["id"] for f in existing}
    added = 0
    for ev in res_events.json():
        if ev["id"] not in existing_ids:
            supabase.table("fights").insert({
                "id": ev["id"],
                "event_name": "Pro Boxing Fight Night",
                "fighter_a": ev["home_team"],
                "fighter_b": ev["away_team"],
                "lock_time": ev["commence_time"],
                "status": "OPEN"
            }).execute()
            added += 1
    print(f"Auto-imported {added} new fights.")

# 2. AUTO-GRADE FINISHED FIGHTS
scores_url = "https://api." + "the-odds-api.com" + "/v4/sports/boxing_boxing/scores"
res_scores = requests.get(scores_url, params={"apiKey": ODDS_API_KEY, "daysFrom": 3}, timeout=15)

if res_scores.status_code == 200:
    graded = 0
    for ev in res_scores.json():
        if ev.get("completed") and ev.get("scores"):
            s1, s2 = ev["scores"][0], ev["scores"][1]
            score1, score2 = int(s1["score"]), int(s2["score"])
            if score1 > score2:
                winner = s1["name"]
            elif score2 > score1:
                winner = s2["name"]
            else:
                winner = "Draw"

            supabase.table("fights").update({
                "status": "FINISHED",
                "actual_winner": winner,
                "actual_method": "Official Result",
                "actual_round": None
            }).eq("id", ev["id"]).eq("status", "OPEN").execute()
            graded += 1
    print(f"Auto-graded {graded} completed fights.")
