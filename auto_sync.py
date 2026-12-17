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
        q = urllib.parse.quote(f"{fighter_name} boxer")
        s_url = f"{WIKI_HOST}/w/api.php?action=query&list=search&srsearch={q}&format=json&srlimit=3"
        hits = [h for h in requests.get(s_url, headers=HEADERS, timeout=8).json().get("query", {}).get("search", []) if " vs" not in h["title"].lower() and "list of" not in h["title"].lower()]
        parts = [p.lower() for p in fighter_name.split() if len(p) > 2]
        matched_hit = next((h for h in hits if all(p in h["title"].lower() for p in parts)), None)
        if not matched_hit and len(parts) >= 2:
            matched_hit = next((h for h in hits if parts[-1] in h["title"].lower() and h["title"].lower().split()[0][:2] == parts[0][:2]), None)
        if not matched_hit:
            print(f"[Record] No matching bio page for: {fighter_name}")
            return "Record TBC"
        page_title = urllib.parse.quote(matched_hit["title"])
        p_url = f"{WIKI_HOST}/w/api.php?action=parse&page={page_title}&prop=text&format=json"
        html = requests.get(p_url, headers=HEADERS, timeout=8).json().get("parse", {}).get("text", {}).get("*", "")
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        rec_m = re.search(r"Total fights\s+\d+\s+Wins\s+(\d+)\s+By knockout\s+(\d+).*?Losses\s+(\d+)(?:\s+By knockout\s+\d+)?(?:\s+Draws\s+(\d+))?", plain, re.IGNORECASE)
        if not rec_m:
            w_m = re.search(r"\bWins\s+(\d+)\b", plain, re.IGNORECASE)
            l_m = re.search(r"\bLosses\s+(\d+)\b", plain, re.IGNORECASE)
            d_m = re.search(r"\bDraws\s+(\d+)\b", plain, re.IGNORECASE)
            ko_m = re.search(r"\bBy knockout\s+(\d+)\b", plain, re.IGNORECASE)
            if w_m and l_m:
                draws = d_m.group(1) if d_m else "0"
                ko_txt = f" ({ko_m.group(1)} KOs)" if ko_m else ""
                res = f"{w_m.group(1)}-{l_m.group(1)}-{draws}{ko_txt}"
                print(f"[Record] {fighter_name} -> {res}")
                return res
        else:
            wins, kos, losses = rec_m.group(1), rec_m.group(2), rec_m.group(3)
            draws = rec_m.group(4) if rec_m.group(4) else "0"
            res = f"{wins}-{losses}-{draws} ({kos} KOs)"
            print(f"[Record] {fighter_name} -> {res}")
            return res
        print(f"[Record] Checked '{matched_hit['title']}', no pro record numbers.")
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
