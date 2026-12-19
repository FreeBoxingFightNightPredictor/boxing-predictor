import os
import re
import hashlib
import requests
from datetime import datetime, timezone, timedelta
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
        title_str = f"{belt_lbl} {'Interim ' if 'interim' in low else ''}World Title" if any(b in belts for b in ["WBA", "WBC", "IBF", "WBO", "The Ring"]) else f"{belt_lbl} Title"
    return weight_found, title_str

def parse_wiki_date(cell_text):
    clean = re.sub(r"\[[^\]]+\]", "", cell_text).strip()
    for fmt in ("%d %B %Y", "%B %d, %Y", "%d %b %Y"):
        try:
            return datetime.strptime(f"{clean} 2026" if "2026" not in clean else clean, fmt).replace(hour=21, minute=0, tzinfo=timezone.utc)
        except Exception:
            pass
    return None

def fetch_wiki_schedule_rows():
    schedule_rows = []
    url = "https://" + WIKI_HOST + "/w/api.php"
    headers = {"User-Agent": "FreeBoxingPredictorBot/1.0 (freeboxingfightnightpredictor@gmail.com)"}
    try:
        res = requests.get(url, params={"action": "parse", "page": "2026_in_boxing", "prop": "text", "format": "json"}, headers=headers, timeout=15)
        if res.status_code != 200:
            return schedule_rows
        html = res.json().get("parse", {}).get("text", {}).get("*", "")
        last_dt, last_venue, last_tv = None, "", ""
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.DOTALL | re.IGNORECASE):
            cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.DOTALL | re.IGNORECASE)]
            if len(cells) < 3:
                continue
            row_joined = " | ".join(cells)
            dt_found = next((parse_wiki_date(c) for c in cells[:2] if parse_wiki_date(c)), None)
            if dt_found:
                last_dt = dt_found
            tv_found = next((lbl for kw, lbl in [("dazn", "DAZN UK"), ("tnt sports", "TNT Sports"), ("sky sports", "Sky Sports"), ("prime video", "Prime Video"), ("amazon", "Prime Video"), ("espn", "ESPN / Sky Sports"), ("netflix", "Netflix"), ("bbc", "BBC Sport"), ("channel 5", "Channel 5"), ("itv", "ITV")] if kw in row_joined.lower()), "")
            if tv_found:
                last_tv = tv_found
            ven_found = next((re.sub(r"\[[^\]]+\]", "", c).strip() for c in cells if any(v in c.lower() for v in ["arena", "stadium", "hall", "centre", "center", "garden", "kingdom", "riyadh", "london", "manchester", "las vegas", "new york"]) and len(c) <= 65 and "vs" not in c.lower()), "")
            if ven_found:
                last_venue = ven_found
            weight_cls, title_info = extract_weight_and_titles(row_joined)
            bout_cell = next((c for c in cells if re.search(r"\b(vs\.?|def\.?)\b", c, flags=re.IGNORECASE)), "")
            schedule_rows.append({"text": f" {normalize_name(row_joined)} ", "bout": bout_cell, "dt": last_dt, "broadcaster": tv_found or last_tv, "venue": ven_found or last_venue, "weight": weight_cls, "title": title_info})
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
    now_utc, cutoff_utc = datetime.now(timezone.utc), datetime.now(timezone.utc) - timedelta(hours=2)
    card_broadcasters, parsed_events, seen_pairs = {}, [], set()
    if res.status_code == 200:
        for ev in (res.json() or []):
            fid, fa, fb, commence = ev.get("id"), (ev.get("home_team") or "").strip(), (ev.get("away_team") or "").strip(), ev.get("commence_time")
            if not (fid and fa and fb and commence):
                continue
            try:
                if datetime.fromisoformat(commence.replace("Z", "+00:00")) <= cutoff_utc:
                    continue
            except Exception:
                continue
            date_key = commence[:10]
            ev_enr, w_enr, t_enr = enrich_bout_details(ev.get("sport_title") or "Pro Fight Night", fa, fb, schedule_rows)
            if "📺" in ev_enr:
                card_broadcasters[date_key] = ev_enr
            parsed_events.append((ev, fid, fa, fb, commence, date_key, ev_enr, w_enr, t_enr))
            seen_pairs.add(frozenset([normalize_name(fa), normalize_name(fb)]))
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
    print(f"Synced {upserted} Odds API fights.")
def sync_wiki_undercards(existing_map, schedule_rows):
    now_utc = datetime.now(timezone.utc)
    start_win, end_win = now_utc - timedelta(hours=4), now_utc + timedelta(days=14)
    existing_pairs = {frozenset([normalize_name(r.get("fighter_a")), normalize_name(r.get("fighter_b"))]) for r in existing_map.values()}
    added = 0
    for item in schedule_rows:
        dt_b, bout_txt = item.get("dt"), item.get("bout") or ""
        if not (dt_b and start_win <= dt_b <= end_win and "vs" in bout_txt.lower()):
            continue
        parts = re.split(r"\bvs\.?\b", bout_txt, maxsplit=1, flags=re.IGNORECASE)
        if len(parts) != 2:
            continue
        fa = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", parts[0]).strip()
        fb = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", parts[1]).strip()
        pair_key = frozenset([normalize_name(fa), normalize_name(fb)])
        if len(fa) < 3 or len(fb) < 3 or pair_key in existing_pairs:
            continue
        wiki_id = "wiki-" + hashlib.md5(f"{dt_b.strftime('%Y-%m-%d')}-{normalize_name(fa)}-{normalize_name(fb)}".encode()).hexdigest()[:16]
        ev_parts = ([item["venue"]] if item.get("venue") else ["Pro Fight Night"]) + ([f"📺 {item['broadcaster']}"] if item.get("broadcaster") else [])
        supabase.table("fights").upsert({"id": wiki_id, "event_name": " • ".join(ev_parts), "fighter_a": fa, "fighter_b": fb, "lock_time": dt_b.isoformat(), "status": "OPEN", "league_scope": "GLOBAL", "weight_class": item.get("weight", ""), "title_info": item.get("title", "")}, on_conflict="id").execute()
        existing_pairs.add(pair_key)
        added += 1
    print(f"Imported {added} extra schedule bouts from Wikipedia.")

def sync_finished_scores(existing_map, schedule_rows):
    res = requests.get("https://" + ODDS_HOST + "/v4/sports/boxing_boxing/scores", params={"apiKey": ODDS_API_KEY, "daysFrom": 3}, timeout=20)
    graded = 0
    if res.status_code == 200:
        for ev in (res.json() or []):
            old_row, scores = existing_map.get(ev.get("id")), ev.get("scores") or []
            if ev.get("completed") and old_row and old_row.get("status") != "FINISHED" and len(scores) >= 2:
                s0_n, s0_v, s1_n, s1_v = scores[0]["name"], int(float(scores[0]["score"])), scores[1]["name"], int(float(scores[1]["score"]))
                winner = s0_n if s0_v > s1_v else (s1_n if s1_v > s0_v else "Draw")
                supabase.table("fights").update({"status": "FINISHED", "actual_winner": winner, "actual_method": old_row.get("actual_method") or "Official Result"}).eq("id", ev["id"]).execute()
                graded += 1
    now_utc = datetime.now(timezone.utc)
    for fid, row in existing_map.items():
        if row.get("status") == "FINISHED" or (row.get("league_scope") or "GLOBAL") != "GLOBAL":
            continue
        try:
            if datetime.fromisoformat(row["lock_time"].replace("Z", "+00:00")) > now_utc:
                continue
        except Exception:
            continue
        fa_n, fb_n = normalize_name(row["fighter_a"]), normalize_name(row["fighter_b"])
        for item in schedule_rows:
            txt = item["text"]
            if len(fa_n) >= 5 and len(fb_n) >= 5 and f" {fa_n} " in txt and f" {fb_n} " in txt and " def " in txt:
                winner = row["fighter_a"] if txt.find(f" {fa_n} ") < txt.find(" def ") else row["fighter_b"]
                method = "KO/TKO" if any(k in txt for k in [" ko ", " tko ", " rtd "]) else ("Decision" if any(k in txt for k in [" ud ", " sd ", " md ", " pts "]) else "Official Result")
                supabase.table("fights").update({"status": "FINISHED", "actual_winner": winner, "actual_method": method}).eq("id", fid).execute()
                graded += 1
                break
    print(f"Auto-graded {graded} completed fights.")

if __name__ == "__main__":
    if supabase and ODDS_API_KEY:
        existing_map = {r["id"]: r for r in (supabase.table("fights").select("*").execute().data or [])}
        schedule_rows = fetch_wiki_schedule_rows()
        sync_upcoming_odds(existing_map, schedule_rows)
        sync_wiki_undercards(existing_map, schedule_rows)
        sync_finished_scores(existing_map, schedule_rows)
