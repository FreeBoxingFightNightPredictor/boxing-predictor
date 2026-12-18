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

WEIGHT_DIVISIONS = [
    ("super-heavyweight", "Super-Heavyweight"), ("heavyweight", "Heavyweight"),
    ("bridgerweight", "Bridgerweight"), ("cruiserweight", "Cruiserweight"),
    ("light-heavyweight", "Light-Heavyweight"), ("light heavyweight", "Light-Heavyweight"),
    ("super-middleweight", "Super-Middleweight"), ("super middleweight", "Super-Middleweight"),
    ("middleweight", "Middleweight"),
    ("super-welterweight", "Super-Welterweight"), ("light-middleweight", "Super-Welterweight"),
    ("welterweight", "Welterweight"),
    ("super-lightweight", "Super-Lightweight"), ("light-welterweight", "Super-Lightweight"),
    ("lightweight", "Lightweight"),
    ("super-featherweight", "Super-Featherweight"), ("junior lightweight", "Super-Featherweight"),
    ("featherweight", "Featherweight"),
    ("super-bantamweight", "Super-Bantamweight"), ("junior featherweight", "Super-Bantamweight"),
    ("bantamweight", "Bantamweight"),
    ("super-flyweight", "Super-Flyweight"), ("flyweight", "Flyweight"),
    ("light-flyweight", "Light-Flyweight"), ("minimumweight", "Minimumweight"), ("strawweight", "Strawweight")
]
def normalize_name(name):
    return re.sub(r"[^a-z0-9 ]", "", (name or "").lower()).strip()

def extract_weight_and_titles(row_text):
    low = row_text.lower()
    weight_found = next((label for kw, label in WEIGHT_DIVISIONS if kw in low), "")
    belts = [b for b in ["WBA", "WBC", "IBF", "WBO", "IBO", "The Ring", "British", "Commonwealth", "European", "BBBofC"] if re.search(rf"\b{re.escape(b.lower())}\b", low)]
    title_str = ""
    if belts:
        belt_lbl = "/".join(belts)
        if any(b in belts for b in ["WBA", "WBC", "IBF", "WBO", "The Ring"]):
            title_str = f"{belt_lbl} {'Interim ' if 'interim' in low else ''}World Title"
        else:
            title_str = f"{belt_lbl} Title"
    return weight_found, title_str

def fetch_wiki_schedule_rows():
    schedule_rows = []
    url = "https://" + WIKI_HOST + "/w/api.php"
    params = {"action": "parse", "page": "2026_in_boxing", "prop": "text", "format": "json"}
    headers = {"User-Agent": "FreeBoxingPredictorBot/1.0 (freeboxingfightnightpredictor@gmail.com)"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=15)
        if res.status_code != 200:
            return schedule_rows
        html = res.json().get("parse", {}).get("text", {}).get("*", "")
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.DOTALL | re.IGNORECASE):
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.DOTALL | re.IGNORECASE)
            clean_cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in cells]
            if len(clean_cells) < 4:
                continue
            row_joined = " | ".join(clean_cells)
            broadcaster = next((lbl for kw, lbl in [("dazn", "DAZN UK"), ("tnt sports", "TNT Sports"), ("sky sports", "Sky Sports"), ("prime video", "Prime Video"), ("amazon", "Prime Video"), ("espn", "ESPN / Sky Sports"), ("netflix", "Netflix"), ("bbc", "BBC Sport"), ("channel 5", "Channel 5"), ("itv", "ITV")] if kw in row_joined.lower()), "")
            venue = next((re.sub(r"\[[^\]]+\]", "", c).strip() for c in clean_cells if any(v in c.lower() for v in ["arena", "stadium", "hall", "centre", "center", "garden", "kingdom", "riyadh", "london", "manchester", "las vegas", "new york"]) and len(c) <= 65 and "vs" not in c.lower()), "")
            weight_cls, title_info = extract_weight_and_titles(row_joined)
            if broadcaster or venue or weight_cls or title_info:
                schedule_rows.append({"text": f" {normalize_name(row_joined)} ", "broadcaster": broadcaster, "venue": venue, "weight": weight_cls, "title": title_info})
    except Exception as e:
        print(f"Wiki schedule lookup skipped: {e}")
    return schedule_rows
def enrich_bout_details(base_event, fighter_a, fighter_b, schedule_rows):
    clean_base = (base_event or "Pro Boxing").strip()
    fa_norm, fb_norm = normalize_name(fighter_a), normalize_name(fighter_b)
    matched = next((item for item in schedule_rows if (len(fa_norm) >= 5 and f" {fa_norm} " in item["text"]) or (len(fb_norm) >= 5 and f" {fb_norm} " in item["text"])), None)
    if not matched:
        return (clean_base if clean_base.lower() != "boxing" else "Pro Fight Night"), "", ""
    parts_out = ([matched["venue"]] if matched.get("venue") else ([clean_base] if clean_base.lower() != "boxing" else [])) + ([f"📺 {matched['broadcaster']}"] if matched.get("broadcaster") else [])
    return (" • ".join(parts_out) if parts_out else "Pro Fight Night"), matched.get("weight", ""), matched.get("title", "")

def calc_implied_pct(dec_odds):
    try:
        val = float(dec_odds)
        return f"{val:.2f} ({round((1.0 / val) * 100)}%)" if val > 1.0 else ""
    except Exception:
        return ""

def sync_upcoming_odds(existing_map, schedule_rows):
    res = requests.get("https://" + ODDS_HOST + "/v4/sports/boxing_boxing/odds", params={"apiKey": ODDS_API_KEY, "regions": "uk,us", "markets": "h2h", "oddsFormat": "decimal"}, timeout=20)
    print(f"Odds API status: {res.status_code} | Remaining credits: {res.headers.get('x-requests-remaining', '?')}")
    if res.status_code != 200:
        return
    now_utc, card_broadcasters, parsed_events = datetime.now(timezone.utc), {}, []
    for ev in (res.json() or []):
        fid, fa, fb, commence = ev.get("id"), (ev.get("home_team") or "").strip(), (ev.get("away_team") or "").strip(), ev.get("commence_time")
        if not (fid and fa and fb and commence):
            continue
        try:
            dt_lock = datetime.fromisoformat(commence.replace("Z", "+00:00"))
            if dt_lock <= now_utc:
                continue
        except Exception:
            continue
        date_key = dt_lock.strftime("%Y-%m-%d")
        ev_enr, w_enr, t_enr = enrich_bout_details(ev.get("sport_title") or "Pro Fight Night", fa, fb, schedule_rows)
        if "📺" in ev_enr:
            card_broadcasters[date_key] = ev_enr
        parsed_events.append((ev, fid, fa, fb, commence, date_key, ev_enr, w_enr, t_enr))
    upserted = 0
    for ev, fid, fa, fb, commence, date_key, ev_enr, w_enr, t_enr in parsed_events:
        prices_a = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fa and o.get("price")]
        prices_b = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fb and o.get("price")]
        old_row = existing_map.get(fid, {})
        if old_row.get("status") == "FINISHED":
            continue
        old_ev = old_row.get("event_name") or ""
        final_event = old_ev if (old_ev and any(k in old_ev.lower() for k in ["dazn", "sky", "tnt", "prime", "matchroom", "queensberry", "boxxer", "netflix"])) else (ev_enr if "📺" in ev_enr else card_broadcasters.get(date_key, ev_enr))
        payload = {"id": fid, "event_name": final_event, "fighter_a": fa, "fighter_b": fb, "lock_time": commence, "status": old_row.get("status") or "OPEN", "league_scope": old_row.get("league_scope") or "GLOBAL", "odds_a": (calc_implied_pct(sum(prices_a) / len(prices_a)) if prices_a else "") or old_row.get("odds_a") or "", "odds_b": (calc_implied_pct(sum(prices_b) / len(prices_b)) if prices_b else "") or old_row.get("odds_b") or "", "record_a": old_row.get("record_a") or "", "record_b": old_row.get("record_b") or "", "weight_class": old_row.get("weight_class") or w_enr, "title_info": old_row.get("title_info") or t_enr}
        supabase.table("fights").upsert(payload, on_conflict="id").execute()
        upserted += 1
    print(f"Synced {upserted} upcoming fights.")

def sync_finished_scores(existing_map):
    res = requests.get("https://" + ODDS_HOST + "/v4/sports/boxing_boxing/scores", params={"apiKey": ODDS_API_KEY, "daysFrom": 3}, timeout=20)
    print(f"Scores API status: {res.status_code} | Remaining credits: {res.headers.get('x-requests-remaining', '?')}")
    if res.status_code != 200:
        return
    graded = 0
    for ev in (res.json() or []):
        old_row = existing_map.get(ev.get("id"))
        scores = ev.get("scores") or []
        if not (ev.get("completed") and old_row and old_row.get("status") != "FINISHED" and len(scores) >= 2):
            continue
        try:
            s0_n, s0_v = scores[0]["name"], int(float(scores[0]["score"]))
            s1_n, s1_v = scores[1]["name"], int(float(scores[1]["score"]))
            winner = s0_n if s0_v > s1_v else (s1_n if s1_v > s0_v else "Draw")
            supabase.table("fights").update({"status": "FINISHED", "actual_winner": winner, "actual_method": old_row.get("actual_method") or "Official Result"}).eq("id", ev["id"]).execute()
            graded += 1
        except Exception as e:
            print(f"Score parse error on {ev.get('id')}: {e}")
    print(f"Auto-graded {graded} completed fights.")

if __name__ == "__main__":
    if not (supabase and ODDS_API_KEY):
        print("Missing SUPABASE_URL, SUPABASE_KEY, or ODDS_API_KEY.")
    else:
        existing_map = {r["id"]: r for r in (supabase.table("fights").select("*").execute().data or [])}
        schedule_rows = fetch_wiki_schedule_rows()
        print(f"Loaded {len(schedule_rows)} schedule rows from Wikipedia.")
        sync_upcoming_odds(existing_map, schedule_rows)
        sync_finished_scores(existing_map)
