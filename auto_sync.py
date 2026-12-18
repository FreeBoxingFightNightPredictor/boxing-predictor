import os
import re
import requests
from datetime import datetime, timezone
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()

supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None

ODDS_HOST = "api." + "the-odds-api." + "com"
WIKI_HOST = "en." + "wikipedia." + "org"

def normalize_name(name):
    return re.sub(r"[^a-z0-9 ]", "", (name or "").lower()).strip()

def fetch_wiki_schedule_rows():
    """Fetches 2026 boxing schedule rows from Wikipedia to extract TV broadcaster & venue at zero API cost."""
    schedule_rows = []
    url = "https://" + WIKI_HOST + "/w/api.php"
    params = {
        "action": "parse",
        "page": "2026_in_boxing",
        "prop": "text",
        "format": "json"
    }
    headers = {"User-Agent": "FreeBoxingPredictorBot/1.0 (freeboxingfightnightpredictor@gmail.com)"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=15)
        if res.status_code != 200:
            return schedule_rows
        html = res.json().get("parse", {}).get("text", {}).get("*", "")
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.DOTALL | re.IGNORECASE)
        for row in rows:
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.DOTALL | re.IGNORECASE)
            clean_cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in cells]
            if len(clean_cells) < 4:
                continue
            row_joined = " | ".join(clean_cells)
            row_norm = f" {normalize_name(row_joined)} "
            broadcaster = ""
            for kw, label in [
                ("dazn", "DAZN UK"),
                ("tnt sports", "TNT Sports"),
                ("sky sports", "Sky Sports"),
                ("prime video", "Prime Video"),
                ("amazon", "Prime Video"),
                ("espn", "ESPN / Sky Sports"),
                ("netflix", "Netflix"),
                ("bbc", "BBC Sport"),
                ("channel 5", "Channel 5"),
                ("itv", "ITV"),
            ]:
                if kw in row_joined.lower():
                    broadcaster = label
                    break
            venue = ""
            for cell in clean_cells:
                if any(v in cell.lower() for v in ["arena", "stadium", "hall", "centre", "center", "garden", "kingdom", "riyadh", "london", "manchester", "las vegas", "new york"]):
                    if len(cell) <= 65 and "vs" not in cell.lower():
                        venue = re.sub(r"\[[^\]]+\]", "", cell).strip()
                        break
            if broadcaster or venue:
                schedule_rows.append({"text": row_norm, "broadcaster": broadcaster, "venue": venue})
    except Exception as e:
        print(f"Wiki schedule lookup skipped: {e}")
    return schedule_rows

def enrich_event_name(base_event, fighter_a, fighter_b, schedule_rows):
    clean_base = (base_event or "Pro Boxing").strip()
    if any(b in clean_base.lower() for b in ["dazn", "sky", "tnt", "prime", "netflix", "bbc", "itv", "channel 5"]):
        return clean_base
    fa_norm = normalize_name(fighter_a)
    fb_norm = normalize_name(fighter_b)
    matched = None
    for item in schedule_rows:
        row_txt = item["text"]
        has_a = len(fa_norm) >= 5 and f" {fa_norm} " in row_txt
        has_b = len(fb_norm) >= 5 and f" {fb_norm} " in row_txt
        if has_a or has_b:
            matched = item
            break
    if not matched:
        return clean_base if clean_base.lower() != "boxing" else "Pro Fight Night"
    parts_out = []
    if matched.get("venue"):
        parts_out.append(matched["venue"])
    elif clean_base.lower() != "boxing":
        parts_out.append(clean_base)
    if matched.get("broadcaster"):
        parts_out.append(f"📺 {matched['broadcaster']}")
    return " • ".join(parts_out) if parts_out else "Pro Fight Night"

def calc_implied_pct(dec_odds):
    try:
        val = float(dec_odds)
        if val > 1.0:
            pct = round((1.0 / val) * 100)
            return f"{val:.2f} ({pct}%)"
    except Exception:
        pass
    return ""

def sync_upcoming_odds(existing_map, schedule_rows):
    url = "https://" + ODDS_HOST + "/v4/sports/boxing_boxing/odds"
    params = {
        "apiKey": ODDS_API_KEY,
        "regions": "uk,us",
        "markets": "h2h",
        "oddsFormat": "decimal"
    }
    res = requests.get(url, params=params, timeout=20)
    print(f"Odds API status: {res.status_code} | Remaining credits: {res.headers.get('x-requests-remaining', '?')}")
    if res.status_code != 200:
        return
    events = res.json() or []
    now_utc = datetime.now(timezone.utc)
    card_broadcasters = {}
    parsed_events = []
    for ev in events:
        fid = ev.get("id")
        fa = (ev.get("home_team") or "").strip()
        fb = (ev.get("away_team") or "").strip()
        commence = ev.get("commence_time")
        if not (fid and fa and fb and commence):
            continue
        try:
            dt_lock = datetime.fromisoformat(commence.replace("Z", "+00:00"))
            if dt_lock <= now_utc:
                continue
        except Exception:
            continue
        date_key = dt_lock.strftime("%Y-%m-%d")
        enriched = enrich_event_name(ev.get("sport_title") or "Pro Fight Night", fa, fb, schedule_rows)
        if "📺" in enriched:
            card_broadcasters[date_key] = enriched
        parsed_events.append((ev, fid, fa, fb, commence, date_key, enriched))

    upserted = 0
    for ev, fid, fa, fb, commence, date_key, enriched in parsed_events:
        prices_a, prices_b = [], []
        for bm in ev.get("bookmakers", []):
            for mkt in bm.get("markets", []):
                if mkt.get("key") == "h2h":
                    for out in mkt.get("outcomes", []):
                        if out.get("name") == fa and out.get("price"):
                            prices_a.append(float(out["price"]))
                        elif out.get("name") == fb and out.get("price"):
                            prices_b.append(float(out["price"]))
        odds_a_str = calc_implied_pct(sum(prices_a) / len(prices_a)) if prices_a else ""
        odds_b_str = calc_implied_pct(sum(prices_b) / len(prices_b)) if prices_b else ""
        old_row = existing_map.get(fid, {})
        if old_row.get("status") == "FINISHED":
            continue
        old_ev = old_row.get("event_name") or ""
        if old_ev and any(k in old_ev.lower() for k in ["dazn", "sky", "tnt", "prime", "matchroom", "queensberry", "boxxer", "netflix"]):
            final_event = old_ev
        elif "📺" in enriched:
            final_event = enriched
        elif date_key in card_broadcasters:
            final_event = card_broadcasters[date_key]
        else:
            final_event = enriched
        payload = {
            "id": fid,
            "event_name": final_event,
            "fighter_a": fa,
            "fighter_b": fb,
            "lock_time": commence,
            "status": old_row.get("status") or "OPEN",
            "league_scope": old_row.get("league_scope") or "GLOBAL",
            "odds_a": odds_a_str or old_row.get("odds_a") or "",
            "odds_b": odds_b_str or old_row.get("odds_b") or "",
            "record_a": old_row.get("record_a") or "",
            "record_b": old_row.get("record_b") or "",
        }
        supabase.table("fights").upsert(payload, on_conflict="id").execute()
        upserted += 1
    print(f"Synced {upserted} upcoming fights.")

def sync_finished_scores(existing_map):
    url = "https://" + ODDS_HOST + "/v4/sports/boxing_boxing/scores"
    params = {
        "apiKey": ODDS_API_KEY,
        "daysFrom": 3
    }
    res = requests.get(url, params=params, timeout=20)
    print(f"Scores API status: {res.status_code} | Remaining credits: {res.headers.get('x-requests-remaining', '?')}")
    if res.status_code != 200:
        return
    events = res.json() or []
    graded = 0
    for ev in events:
        if not ev.get("completed"):
            continue
        fid = ev.get("id")
        old_row = existing_map.get(fid)
        if not old_row or old_row.get("status") == "FINISHED":
            continue
        scores = ev.get("scores") or []
        if len(scores) < 2:
            continue
        try:
            s0_name, s0_val = scores[0]["name"], int(float(scores[0]["score"]))
            s1_name, s1_val = scores[1]["name"], int(float(scores[1]["score"]))
            if s0_val > s1_val:
                winner = s0_name
            elif s1_val > s0_val:
                winner = s1_name
            else:
                winner = "Draw"
            supabase.table("fights").update({
                "status": "FINISHED",
                "actual_winner": winner,
                "actual_method": old_row.get("actual_method") or "Official Result",
            }).eq("id", fid).execute()
            graded += 1
        except Exception as e:
            print(f"Score parse error on {fid}: {e}")
    print(f"Auto-graded {graded} completed fights.")

if __name__ == "__main__":
    if not (supabase and ODDS_API_KEY):
        print("Missing SUPABASE_URL, SUPABASE_KEY, or ODDS_API_KEY.")
    else:
        existing_rows = supabase.table("fights").select("*").execute().data or []
        existing_map = {r["id"]: r for r in existing_rows}
        schedule_rows = fetch_wiki_schedule_rows()
        print(f"Loaded {len(schedule_rows)} schedule rows from Wikipedia.")
        sync_upcoming_odds(existing_map, schedule_rows)
        sync_finished_scores(existing_map)
