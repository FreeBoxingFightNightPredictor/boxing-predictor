import os
import re
import urllib.parse
import requests
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
HEADERS = {"User-Agent": "UKBoxingPredictor/1.0 (contact@ukboxingpredictor.co.uk)"}
ODDS_HOST = "https://" + ".".join(["api", "the-odds-api", "com"])
WIKI_HOST = "https://" + ".".join(["en", "wikipedia", "org"])

def fetch_fighter_record(fighter_name):
    try:
        q = urllib.parse.quote(f'intitle:"{fighter_name}" boxer')
        s_url = f"{WIKI_HOST}/w/api.php?action=query&list=search&srsearch={q}&format=json&srlimit=3"
        s_res = requests.get(s_url, headers=HEADERS, timeout=8).json()
        hits = [h for h in s_res.get("query", {}).get("search", []) if " vs" not in h["title"].lower() and "list of" not in h["title"].lower()]
        if not hits:
            q_alt = urllib.parse.quote(f'intitle:"{fighter_name}"')
            hits = [h for h in requests.get(f"{WIKI_HOST}/w/api.php?action=query&list=search&srsearch={q_alt}&format=json&srlimit=2", headers=HEADERS, timeout=8).json().get("query", {}).get("search", []) if " vs" not in h["title"].lower()]
        for hit in hits:
            page_title = urllib.parse.quote(hit["title"])
            p_url = f"{WIKI_HOST}/w/api.php?action=parse&page={page_title}&prop=wikitext&section=0&format=json"
            wikitext = requests.get(p_url, headers=HEADERS, timeout=8).json().get("parse", {}).get("wikitext", {}).get("*", "")
            w_m = re.search(r"\|\s*(?:wins|mma_kowin|box_win)\s*=\s*(\d+)", wikitext, re.IGNORECASE)
            l_m = re.search(r"\|\s*(?:losses|box_loss)\s*=\s*(\d+)", wikitext, re.IGNORECASE)
            d_m = re.search(r"\|\s*(?:draws|box_draw)\s*=\s*(\d+)", wikitext, re.IGNORECASE)
            ko_m = re.search(r"\|\s*(?:KO|ko)\s*=\s*(\d+)", wikitext, re.IGNORECASE)
            if w_m and l_m and ("box" in wikitext.lower() or "welterweight" in wikitext.lower() or "heavyweight" in wikitext.lower() or "lightweight" in wikitext.lower() or "middleweight" in wikitext.lower() or "featherweight" in wikitext.lower() or "bantamweight" in wikitext.lower() or "flyweight" in wikitext.lower()):
                wins, losses = w_m.group(1), l_m.group(1)
                draws = d_m.group(1) if d_m else "0"
                ko_txt = f" ({ko_m.group(1)} KOs)" if ko_m else ""
                res = f"{wins}-{losses}-{draws}{ko_txt}"
                print(f"[Record] {fighter_name} -> {res}")
                return res
        print(f"[Record] No verified bio record for: {fighter_name}")
    except Exception as e:
        print(f"[Record] Error for {fighter_name}: {e}")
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
