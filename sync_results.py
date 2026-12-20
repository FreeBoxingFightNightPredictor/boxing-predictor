import os
import requests
from datetime import datetime, timezone, timedelta
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
ODDS_API_KEY = os.environ["ODDS_API_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def norm(name):
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())

def fetch_completed_results():
    results = {}
    # 1. Primary: The Odds API Boxing Scores (daysFrom=3)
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
                entry = {"status": "FINISHED", "winner": winner, "method": "Draw" if winner == "Draw" else "Official Result"}
                results[ev["id"]] = entry
                results[key] = entry
    except Exception as e:
        print("Odds API error:", e)

    # 2. Fast Secondary: ESPN Boxing Scoreboard (catches results + KO/Decision + Cancellations)
    try:
        er = requests.get("https://espn.com", timeout=15)
        if er.status_code == 200:
            for ev in er.json().get("events", []):
                comp = (ev.get("competitions") or [{}])[0]
                st_type = comp.get("status", {}).get("type", {})
                st_name = (st_type.get("name") or "").upper()
                cands = comp.get("competitors", [])
                if len(cands) < 2:
                    continue
                names = [c.get("athlete", {}).get("displayName", "") for c in cands]
                key = tuple(sorted([norm(names[0]), norm(names[1])]))
                if any(x in st_name for x in ["CANCEL", "POSTPON", "ABANDON"]):
                    results.setdefault(key, {"status": "CANCELLED", "winner": "Cancelled", "method": "Cancelled"})
                    continue
                if not st_type.get("completed"):
                    continue
                win_c = next((c for c in cands if c.get("winner")), None)
                winner = win_c.get("athlete", {}).get("displayName") if win_c else "Draw"
                detail = (st_type.get("detail") or "").upper()
                method = "KO/TKO" if any(k in detail for k in ["KO", "TKO", "RTD"]) else ("Draw" if winner == "Draw" else "Decision")
                results.setdefault(key, {"status": "FINISHED", "winner": winner, "method": method})
    except Exception as e:
        print("ESPN error:", e)

    # 3. Third Source: TheSportsDB Boxing Events (past 4 days, catches UK/DAZN/Queensberry bouts)
    for d_off in range(0, 4):
        day_str = (datetime.now(timezone.utc) - timedelta(days=d_off)).strftime("%Y-%m-%d")
        try:
            sr = requests.get(
                "https://thesportsdb.com",
                params={"d": day_str, "s": "Fighting"},
                timeout=15,
            )
            if sr.status_code == 200:
                for ev in (sr.json().get("events") or []):
                    if (ev.get("strLeague") or "").lower().find("box") == -1 and str(ev.get("idLeague")) != "4443":
                        continue
                    fa, fb = ev.get("strHomeTeam") or "", ev.get("strAwayTeam") or ""
                    if not (fa and fb):
                        continue
                    key = tuple(sorted([norm(fa), norm(fb)]))
                    st_raw = (ev.get("strStatus") or "").upper()
                    if any(x in st_raw for x in ["CANCEL", "POSTPON", "ABD"]):
                        results.setdefault(key, {"status": "CANCELLED", "winner": "Cancelled", "method": "Cancelled"})
                        continue
                    hs, as_ = ev.get("intHomeScore"), ev.get("intAwayScore")
                    if hs is not None and as_ is not None:
                        hi, ai = int(hs), int(as_)
                        winner = "Draw" if hi == ai else (fa if hi > ai else fb)
                        results.setdefault(key, {"status": "FINISHED", "winner": winner, "method": "Draw" if winner == "Draw" else "Official Result"})
        except Exception as e:
            print("TheSportsDB error:", e)
    return results

def main():
    open_fights = supabase.table("fights").select("*").not_.in_("status", ["FINISHED", "CANCELLED"]).execute().data or []
    if not open_fights:
        return
    completed = fetch_completed_results()
    for f in open_fights:
        pair_key = tuple(sorted([norm(f.get("fighter_a")), norm(f.get("fighter_b"))]))
        match = completed.get(f["id"]) or completed.get(pair_key)
        if not match:
            continue
        if match["status"] == "CANCELLED":
            supabase.table("fights").update({"status": "CANCELLED", "actual_winner": "Cancelled", "actual_method": "Cancelled"}).eq("id", f["id"]).execute()
            continue
        w_raw = match["winner"]
        w_final = f["fighter_a"] if norm(w_raw) == norm(f["fighter_a"]) else (f["fighter_b"] if norm(w_raw) == norm(f["fighter_b"]) else ("Draw" if w_raw == "Draw" else ""))
        if w_final:
            supabase.table("fights").update({"status": "FINISHED", "actual_winner": w_final, "actual_method": match["method"]}).eq("id", f["id"]).execute()

if __name__ == "__main__":
    main()
