import os
import requests
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
ODDS_API_KEY = os.environ["ODDS_API_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def norm(name):
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())

def fetch_completed_results():
    results = {}
    # 1. Primary: The Odds API Boxing Scores (last 3 days)
    try:
        r = requests.get(
            "https://the-odds-api.com",
            params={"apiKey": ODDS_API_KEY, "daysFrom": 3},
            timeout=15,
        )
        if r.status_code == 200:
            for ev in r.json():
                if not ev.get("completed") or not ev.get("scores"):
                    continue
                s_map = {s["name"]: int(float(s["score"])) for s in ev["scores"] if s.get("score") is not None}
                if len(s_map) < 2:
                    continue
                items = list(s_map.items())
                winner = "Draw" if items[0][1] == items[1][1] else max(items, key=lambda x: x[1])[0]
                key = tuple(sorted([norm(ev.get("home_team")), norm(ev.get("away_team"))]))
                entry = {"winner": winner, "method": "Draw" if winner == "Draw" else "Official Result"}
                results[ev["id"]] = entry
                results[key] = entry
    except Exception as e:
        print("Odds API error:", e)

    # 2. Fast Secondary: ESPN Public Boxing Scoreboard (catches bouts faster + KO/Decision method)
    try:
        er = requests.get(
            "https://espn.com",
            timeout=15,
        )
        if er.status_code == 200:
            for ev in er.json().get("events", []):
                comp = (ev.get("competitions") or [{}])[0]
                if not comp.get("status", {}).get("type", {}).get("completed"):
                    continue
                cands = comp.get("competitors", [])
                if len(cands) < 2:
                    continue
                names = [c.get("athlete", {}).get("displayName", "") for c in cands]
                win_c = next((c for c in cands if c.get("winner")), None)
                winner = win_c.get("athlete", {}).get("displayName") if win_c else "Draw"
                detail = (comp.get("status", {}).get("type", {}).get("detail") or "").upper()
                method = "KO/TKO" if any(k in detail for k in ["KO", "TKO", "RTD"]) else ("Draw" if winner == "Draw" else "Decision")
                key = tuple(sorted([norm(names[0]), norm(names[1])]))
                if key not in results:
                    results[key] = {"winner": winner, "method": method}
    except Exception as e:
        print("ESPN fallback error:", e)
    return results

def main():
    open_fights = supabase.table("fights").select("*").neq("status", "FINISHED").execute().data or []
    if not open_fights:
        print("No open fights to grade.")
        return
    completed = fetch_completed_results()
    print(f"Found {len(completed)} completed entries across feeds.")
    for f in open_fights:
        pair_key = tuple(sorted([norm(f.get("fighter_a")), norm(f.get("fighter_b"))]))
        match = completed.get(f["id"]) or completed.get(pair_key)
        if not match:
            continue
        w_raw = match["winner"]
        if norm(w_raw) == norm(f["fighter_a"]):
            w_final = f["fighter_a"]
        elif norm(w_raw) == norm(f["fighter_b"]):
            w_final = f["fighter_b"]
        elif w_raw == "Draw":
            w_final = "Draw"
        else:
            continue
        supabase.table("fights").update({
            "status": "FINISHED",
            "actual_winner": w_final,
            "actual_method": match["method"],
        }).eq("id", f["id"]).execute()
        print(f"Auto-graded: {f['fighter_a']} vs {f['fighter_b']} -> {w_final} ({match['method']})")

if __name__ == "__main__":
    main()
