import os
import re
import urllib.parse
import requests
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
ODDS_HOST = "https://" + ".".join(["api", "the-odds-api", "com"])
TAPO_HOST = "https://" + ".".join(["www", "tapology", "com"])
WIKI_HOST = "https://" + ".".join(["en", "wikipedia", "org"])

def fetch_fighter_record(fighter_name):
    try:
        q = urllib.parse.quote(fighter_name)
        t_url = f"{TAPO_HOST}/search?term={q}&search=Search&mainSearchFilter=fighters"
        t_resp = requests.get(t_url, headers=HEADERS, timeout=10)
        if t_resp.status_code == 200:
            plain_t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t_resp.text))
            m = re.search(rf"{re.escape(fighter_name)}.*?(\d{{1,2}}-\d{{1,2}}-\d{{1,2}})", plain_t, re.IGNORECASE)
            if m:
                rec = m.group(1)
                print(f"[Record-Tapology] {fighter_name} -> {rec}")
                return rec
    except Exception as e:
        print(f"[Record-Tapology] Error for {fighter_name}: {e}")
    try:
        slug = urllib.parse.quote(fighter_name.replace(" ", "_"))
        w_resp = requests.get(f"{WIKI_HOST}/api/rest_v1/page/summary/{slug}", headers=HEADERS, timeout=8)
        if w_resp.status_code == 200:
            wm = re.search(r"\b(\d{1,2}[–\-]\d{1,2}[–\-]\d{1,2})\b", w_resp.json().get("extract", ""))
            if wm:
                rec = wm.group(1).replace("–", "-")
                print(f"[Record-Wiki] {fighter_name} -> {rec}")
                return rec
    except Exception:
        pass
    print(f"[Record] Not found for: {fighter_name}")
    return "Record TBC"
def extract_best_uk_odds(event_obj, fighter_a, fighter_b):
    prices_a, prices_b = [], []
    for bm in event_obj.get("bookmakers", []):
        for mkt in bm.get("markets", []):
            if mkt.get("key") != "h2h":
                continue
            for out in mkt.get("outcomes", []):
                name, price = out.get("name", ""), float(out.get("price", 0) or 0)
                if price <= 1.0:
                    continue
                if name.lower() == fighter_a.lower():
                    prices_a.append(price)
                elif name.lower() == fighter_b.lower():
                    prices_b.append(price)
    def fmt_odds(p_list):
        if not p_list:
            return "Odds TBC"
        avg_dec = sum(p_list) / len(p_list)
        imp_pct = round((1.0 / avg_dec) * 100)
        return f"{avg_dec:.2f} ({imp_pct}%)"
    return fmt_odds(prices_a), fmt_odds(prices_b)
def sync_upcoming_fights():
    existing_res = supabase.table("fights").select("id,record_a,record_b").execute().data or []
    existing_map = {row["id"]: row for row in existing_res}
    url = f"{ODDS_HOST}/v4/sports/boxing_boxing/odds/?apiKey={ODDS_API_KEY}&regions=uk,us&markets=h2h&oddsFormat=decimal"
    resp = requests.get(url, timeout=15)
    if resp.status_code != 200:
        print(f"Odds fetch status {resp.status_code}: {resp.text}")
        return
    events = resp.json()
    print(f"Fetched {len(events)} boxing events from The Odds API.")
    for ev in events:
        fid = ev.get("id")
        fa, fb = ev.get("home_team", "").strip(), ev.get("away_team", "").strip()
        if not (fid and fa and fb):
            continue
        odds_a, odds_b = extract_best_uk_odds(ev, fa, fb)
        prev = existing_map.get(fid, {})
        rec_a = prev.get("record_a") if prev.get("record_a") and prev.get("record_a") != "Record TBC" else fetch_fighter_record(fa)
        rec_b = prev.get("record_b") if prev.get("record_b") and prev.get("record_b") != "Record TBC" else fetch_fighter_record(fb)
        payload = {"id": fid, "event_name": ev.get("sport_title", "Pro Boxing"), "fighter_a": fa, "fighter_b": fb, "lock_time": ev.get("commence_time"), "status": "OPEN", "league_scope": "GLOBAL", "record_a": rec_a, "record_b": rec_b, "odds_a": odds_a, "odds_b": odds_b}
        if fid in existing_map:
            supabase.table("fights").update({"lock_time": payload["lock_time"], "record_a": rec_a, "record_b": rec_b, "odds_a": odds_a, "odds_b": odds_b}).eq("id", fid).execute()
        else:
            supabase.table("fights").insert(payload).execute()

def sync_completed_results():
    url = f"{ODDS_HOST}/v4/sports/boxing_boxing/scores/?apiKey={ODDS_API_KEY}&daysFrom=3"
    resp = requests.get(url, timeout=15)
    if resp.status_code != 200:
        return
    for ev in resp.json():
        if not ev.get("completed"):
            continue
        fid = ev.get("id")
        scores = ev.get("scores") or []
        if len(scores) < 2:
            continue
        s0, s1 = int(scores[0].get("score", 0)), int(scores[1].get("score", 0))
        winner = "Draw" if s0 == s1 else (scores[0]["name"] if s0 > s1 else scores[1]["name"])
        supabase.table("fights").update({"status": "FINISHED", "actual_winner": winner, "actual_method": "Official Result"}).eq("id", fid).eq("status", "OPEN").execute()

if __name__ == "__main__":
    sync_upcoming_fights()
    sync_completed_results()
    print("Boxing sync complete.")
