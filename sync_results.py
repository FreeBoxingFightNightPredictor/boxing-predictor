import os
import re
import unicodedata
import requests
from datetime import datetime, timezone, timedelta
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

ODDS_HOST = "https://the-odds-api.com"
ESPN_HOST = "https://espn.com"
SPORTSDB_HOST = "https://thesportsdb.com"


def norm(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"['\"].*?['\"]", " ", s)
    return "".join(ch for ch in s if ch.isalnum())


def last_name_norm(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii").lower()
    parts = [re.sub(r"[^a-z0-9]", "", p) for p in s.split() if len(re.sub(r"[^a-z0-9]", "", p)) >= 2]
    return parts[-1] if parts else ""


def parse_method_and_round(detail_text, winner):
    if winner == "Draw":
        return "Draw", None
    up = (detail_text or "").upper()
    rd_m = re.search(r"\b(?:R|RD|ROUND)\s*0?([1-9]|1[0-2])\b", up)
    rd_num = int(rd_m.group(1)) if rd_m else None
    if any(k in up for k in ["KO", "TKO", "RTD", "STOPPAGE", "DQ"]):
        return "KO/TKO", rd_num
    if any(k in up for k in ["DEC", "UD", "SD", "MD", "PTS", "POINTS", "TD"]):
        return "Decision", None
    return "Official Result", None


def upsert_result(results, fa, fb, entry, ev_id=""):
    k_full = tuple(sorted([norm(fa), norm(fb)]))
    k_last = tuple(sorted([last_name_norm(fa), last_name_norm(fb)]))
    for k in ([ev_id] if ev_id else []) + [k_full, k_last]:
        if not k or (isinstance(k, tuple) and not all(k)):
            continue
        cur = results.get(k)
        if (
            not cur
            or (cur.get("method") == "Official Result" and entry.get("method") != "Official Result")
            or (not cur.get("round") and entry.get("round"))
        ):
            results[k] = entry


def fetch_completed_results():
    results = {}

    # 1. The Odds API v4 Scores Endpoint
    if ODDS_API_KEY:
        try:
            sport_keys = ["boxing_boxing"]
            sp_res = requests.get(f"https://{ODDS_HOST}/v4/sports", params={"apiKey": ODDS_API_KEY}, timeout=15)
            if sp_res.status_code == 200:
                found = [
                    s["key"]
                    for s in (sp_res.json() or [])
                    if "boxing" in (s.get("key", "") + s.get("group", "")).lower()
                ]
                if found:
                    sport_keys = found

            for sk in sport_keys:
                r = requests.get(
                    f"https://{ODDS_HOST}/v4/sports/{sk}/scores",
                    params={"apiKey": ODDS_API_KEY, "daysFrom": 3},
                    timeout=15,
                )
                if r.status_code != 200:
                    continue
                for ev in r.json():
                    if not ev.get("completed") or not ev.get("scores"):
                        continue
                    s_map = {s["name"]: int(float(s["score"])) for s in ev["scores"] if s.get("score") is not None}
                    if len(s_map) < 2:
                        continue
                    items = list(s_map.items())
                    winner = "Draw" if items[0][1] == items[1][1] else max(items, key=lambda x: x[1])[0]
                    entry = {
                        "status": "FINISHED",
                        "winner": winner,
                        "method": "Draw" if winner == "Draw" else "Official Result",
                        "round": None,
                    }
                    upsert_result(results, ev.get("home_team"), ev.get("away_team"), entry, ev.get("id", ""))
        except Exception as e:
            print("Odds API error:", e)

    # 2. ESPN Boxing Scoreboard API (Yesterday & Today UTC)
    try:
        now_utc = datetime.now(timezone.utc)
        date_range = f"{(now_utc - timedelta(days=2)).strftime('%Y%m%d')}-{(now_utc + timedelta(days=1)).strftime('%Y%m%d')}"
        er = requests.get(
            f"https://{ESPN_HOST}/apis/site/v2/sports/boxing/scoreboard",
            params={"dates": date_range, "limit": 100},
            timeout=15,
        )
        if er.status_code == 200:
            for ev in er.json().get("events", []):
                for comp in ev.get("competitions") or []:
                    st_type = comp.get("status", {}).get("type", {})
                    st_name = (st_type.get("name") or "").upper()
                    cands = comp.get("competitors", [])
                    if len(cands) < 2:
                        continue
                    names = [c.get("athlete", {}).get("displayName", "") for c in cands]
                    if any(x in st_name for x in ["CANCEL", "POSTPON", "ABANDON"]):
                        upsert_result(
                            results,
                            names[0],
                            names[1],
                            {"status": "CANCELLED", "winner": "Cancelled", "method": "Cancelled", "round": None},
                        )
                        continue
                    if not st_type.get("completed"):
                        continue
                    win_c = next((c for c in cands if c.get("winner")), None)
                    winner = win_c.get("athlete", {}).get("displayName") if win_c else "Draw"
                    detail = f"{st_type.get('detail', '')} {st_type.get('shortDetail', '')}"
                    method, rd_num = parse_method_and_round(detail, winner)
                    upsert_result(
                        results,
                        names[0],
                        names[1],
                        {"status": "FINISHED", "winner": winner, "method": method, "round": rd_num},
                    )
    except Exception as e:
        print("ESPN error:", e)

    # 3. TheSportsDB v1 API (Last 4 Days)
    for d_off in range(0, 4):
        day_str = (datetime.now(timezone.utc) - timedelta(days=d_off)).strftime("%Y-%m-%d")
        try:
            sr = requests.get(
                f"https://{SPORTSDB_HOST}/api/v1/json/3/eventsday.php",
                params={"d": day_str, "s": "Fighting"},
                timeout=15,
            )
            if sr.status_code == 200:
                for ev in sr.json().get("events") or []:
                    if "box" not in (ev.get("strLeague") or "").lower() and str(ev.get("idLeague")) != "4443":
                        continue
                    fa, fb = ev.get("strHomeTeam") or "", ev.get("strAwayTeam") or ""
                    if not (fa and fb):
                        continue
                    st_raw = (ev.get("strStatus") or "").upper()
                    if any(x in st_raw for x in ["CANCEL", "POSTPON", "ABD"]):
                        upsert_result(
                            results,
                            fa,
                            fb,
                            {"status": "CANCELLED", "winner": "Cancelled", "method": "Cancelled", "round": None},
                        )
                        continue
                    hs, as_ = ev.get("intHomeScore"), ev.get("intAwayScore")
                    if hs is not None and as_ is not None:
                        hi, ai = int(hs), int(as_)
                        winner = "Draw" if hi == ai else (fa if hi > ai else fb)
                        method, rd_num = parse_method_and_round(ev.get("strResult") or "", winner)
                        upsert_result(
                            results,
                            fa,
                            fb,
                            {"status": "FINISHED", "winner": winner, "method": method, "round": rd_num},
                        )
        except Exception as e:
            print("TheSportsDB error:", e)

    return results


def main():
    open_fights = (
        supabase.table("fights").select("*").not_.in_("status", ["FINISHED", "CANCELLED"]).execute().data or []
    )
    if not open_fights:
        return
    completed = fetch_completed_results()
    updated_count = 0
    for f in open_fights:
        k_full = tuple(sorted([norm(f.get("fighter_a")), norm(f.get("fighter_b"))]))
        k_last = tuple(sorted([last_name_norm(f.get("fighter_a")), last_name_norm(f.get("fighter_b"))]))
        match = completed.get(f["id"]) or completed.get(k_full) or completed.get(k_last)
        if not match:
            continue
        if match["status"] == "CANCELLED":
            supabase.table("fights").update(
                {"status": "CANCELLED", "actual_winner": "Cancelled", "actual_method": "Cancelled", "actual_round": None}
            ).eq("id", f["id"]).execute()
            updated_count += 1
            continue
        w_raw = match["winner"]
        w_final = (
            f["fighter_a"]
            if (norm(w_raw) == norm(f["fighter_a"]) or last_name_norm(w_raw) == last_name_norm(f["fighter_a"]))
            else (
                f["fighter_b"]
                if (norm(w_raw) == norm(f["fighter_b"]) or last_name_norm(w_raw) == last_name_norm(f["fighter_b"]))
                else ("Draw" if w_raw == "Draw" else "")
            )
        )
        if w_final:
            supabase.table("fights").update(
                {
                    "status": "FINISHED",
                    "actual_winner": w_final,
                    "actual_method": match["method"],
                    "actual_round": match.get("round"),
                }
            ).eq("id", f["id"]).execute()
            updated_count += 1
    print(f"Auto-graded {updated_count} fight(s).")


if __name__ == "__main__":
    main()
