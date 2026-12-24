import os
import re
import hashlib
import requests
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None

ODDS_HOST = "api." + "the-odds-api." + "com"
ESPN_API_HOST = "site." + "api." + "espn." + "com"
FLASH_HOST = "m." + "flashscore." + "co.uk"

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
    ("light-flyweight", "Light-Flyweight"), ("minimumweight", "Minimumweight"), ("strawweight", "Strawweight"),
]

def normalize_name(name):
    return re.sub(r"[^a-z0-9 ]", "", (name or "").lower()).strip()

def extract_weight_and_titles(row_text):
    low = (row_text or "").lower()
    weight_found = next((label for kw, label in WEIGHT_DIVISIONS if kw in low), "")
    belts = [b for b in ["WBA", "WBC", "IBF", "WBO", "IBO", "The Ring", "British", "Commonwealth", "European", "BBBofC"] if re.search(rf"\b{re.escape(b.lower())}\b", low)]
    title_str = ""
    if belts:
        belt_lbl = "/".join(belts)
        title_str = f"{belt_lbl} {'Interim ' if 'interim' in low else ''}World Title" if any(b in belts for b in ["WBA", "WBC", "IBF", "WBO", "The Ring"]) else f"{belt_lbl} Title"
    return weight_found, title_str
def fetch_flashscore_bouts():
    bouts, seen_pairs = [], set()
    uk_now = datetime.now(ZoneInfo("Europe/London"))
    hdrs = {"User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 Chrome/131.0.0.0 Mobile Safari/537.36"}
    pages = [(0, f"https://{FLASH_HOST}/boxing/")]
    try:
        r0 = requests.get(pages[0][1], headers=hdrs, timeout=15)
        print(f"Flashscore Boxing status: {r0.status_code} | len: {len(r0.text)}")
        if r0.status_code == 200:
            tm_m = re.search(r'href="([^"]+)"[^>]*>\s*Tomorrow\s*<', r0.text, re.I)
            if tm_m:
                href = tm_m.group(1)
                pages.append((1, href if href.startswith("http") else f"https://{FLASH_HOST}{href}"))
            html_list = [(0, r0.text)]
            for d_off, u_pg in pages[1:]:
                rp = requests.get(u_pg, headers=hdrs, timeout=15)
                if rp.status_code == 200:
                    html_list.append((d_off, rp.text))
            for d_off, html in html_list:
                target_d = (uk_now + timedelta(days=d_off)).date()
                txt = re.sub(r"<[^>]+>", "\n", html)
                cur_wt, cur_title = "", ""
                for raw_ln in txt.splitlines():
                    ln = re.sub(r"\s+", " ", raw_ln).strip()
                    if not ln:
                        continue
                    if ":" in ln and len(ln) < 60 and not re.match(r"^\d{1,2}:\d{2}\b", ln):
                        w_f, t_f = extract_weight_and_titles(ln)
                        if w_f or t_f:
                            cur_wt, cur_title = w_f, t_f
                    m = re.match(r"^(\d{1,2}):(\d{2})\s+(.+?)\s+-\s+(.+?)(?:\s+(\d+)\s*-\s*(\d+)|\s+-)?$", ln)
                    if m:
                        hh, mm = int(m.group(1)), int(m.group(2))
                        fa, fb = m.group(3).strip(), m.group(4).strip()
                        if len(fa) < 4 or len(fb) < 4 or " " not in fa or " " not in fb:
                            continue
                        pk = frozenset([normalize_name(fa), normalize_name(fb)])
                        if pk in seen_pairs:
                            continue
                        seen_pairs.add(pk)
                        dt_uk = datetime(target_d.year, target_d.month, target_d.day, hh, mm, tzinfo=ZoneInfo("Europe/London"))
                        is_done = m.group(5) is not None and m.group(6) is not None
                        win_nm = ""
                        if is_done:
                            sa, sb = int(m.group(5)), int(m.group(6))
                            win_nm = "Draw" if sa == sb else (fa if sa > sb else fb)
                        bid = "fs-" + hashlib.md5(f"{target_d.isoformat()}-{normalize_name(fa)}-{normalize_name(fb)}".encode()).hexdigest()[:14]
                        bouts.append({"id": bid, "event_name": "Pro Fight Night", "fighter_a": fa, "fighter_b": fb, "record_a": "", "record_b": "", "weight_class": cur_wt, "title_info": cur_title, "lock_time": dt_uk.astimezone(timezone.utc).isoformat(), "completed": is_done, "winner": win_nm, "method": "Draw" if win_nm == "Draw" else "Official Result", "round": None})
    except Exception as e:
        print(f"Flashscore Boxing error: {e}")
    print(f"Flashscore parsed {len(bouts)} bouts.")
    return bouts
def fetch_espn_bouts():
    bouts, seen_ids, now_utc = [], set(), datetime.now(timezone.utc)
    url = f"https://{ESPN_API_HOST}/apis/site/v2/sports/boxing/scoreboard"
    for wk in range(4):
        s_dt = now_utc - timedelta(days=2) + timedelta(days=wk * 7)
        e_dt = s_dt + timedelta(days=7)
        try:
            res = requests.get(url, params={"dates": f"{s_dt.strftime('%Y%m%d')}-{e_dt.strftime('%Y%m%d')}", "limit": 100}, timeout=15)
            if res.status_code != 200:
                continue
            for ev in (res.json().get("events") or []):
                ev_title = (ev.get("name") or ev.get("shortName") or "Pro Fight Night").strip()
                for comp in (ev.get("competitions") or []):
                    cid = str(comp.get("id") or "")
                    if cid and cid in seen_ids:
                        continue
                    fighters = comp.get("competitors") or []
                    if len(fighters) < 2:
                        continue
                    fa = (fighters[0].get("athlete", {}).get("displayName") or fighters[0].get("team", {}).get("displayName") or "").strip()
                    fb = (fighters[1].get("athlete", {}).get("displayName") or fighters[1].get("team", {}).get("displayName") or "").strip()
                    if len(fa) < 3 or len(fb) < 3:
                        continue
                    if cid:
                        seen_ids.add(cid)
                    rec_a = next((r.get("summary", "") for r in (fighters[0].get("records") or []) if r.get("summary")), "")
                    rec_b = next((r.get("summary", "") for r in (fighters[1].get("records") or []) if r.get("summary")), "")
                    dt_raw = comp.get("date") or ev.get("date") or ""
                    try:
                        dt_obj = datetime.fromisoformat(dt_raw.replace("Z", "+00:00"))
                    except Exception:
                        continue
                    venue_name = (comp.get("venue") or {}).get("fullName") or ""
                    bcasts = [b.get("names", [""])[0] for b in (comp.get("broadcasts") or []) if b.get("names")]
                    tv_str = f"📺 {bcasts[0]}" if bcasts else ""
                    ev_parts = [p for p in [venue_name or ev_title, tv_str] if p]
                    notes = " ".join(n.get("headline", "") for n in (comp.get("notes") or []))
                    w_cls, t_inf = extract_weight_and_titles(f"{notes} {ev_title}")
                    st_type = (comp.get("status") or {}).get("type") or {}
                    is_done = bool(st_type.get("completed"))
                    winner_name, method_str, round_num = "", "", None
                    if is_done:
                        w_obj = next((c for c in fighters if c.get("winner")), None)
                        if w_obj:
                            winner_name = (w_obj.get("athlete", {}).get("displayName") or "").strip()
                        elif st_type.get("description", "").lower() in ["draw", "majority draw", "split draw"]:
                            winner_name = "Draw"
                        det = (st_type.get("detail") or st_type.get("shortDetail") or "").upper()
                        if any(k in det for k in ["KO", "TKO", "RTD"]):
                            method_str = "KO/TKO"
                            rm = re.search(r"(?:R|RD|ROUND)\s*0?([1-9]|1[0-2])", det)
                            round_num = int(rm.group(1)) if rm else None
                        elif any(k in det for k in ["UD", "SD", "MD", "DEC", "PTS"]):
                            method_str = "Decision"
                        else:
                            method_str = "Official Result"
                    bouts.append({"id": f"espn-{cid or hashlib.md5(f'{normalize_name(fa)}-{normalize_name(fb)}'.encode()).hexdigest()[:12]}", "event_name": " • ".join(ev_parts) if ev_parts else "Pro Fight Night", "fighter_a": fa, "fighter_b": fb, "record_a": rec_a, "record_b": rec_b, "weight_class": w_cls, "title_info": t_inf, "lock_time": dt_obj.isoformat(), "completed": is_done, "winner": winner_name, "method": method_str, "round": round_num})
        except Exception as e:
            print(f"ESPN week {wk} error: {e}")
    print(f"ESPN API parsed {len(bouts)} bouts.")
    return bouts
def calc_implied_pct(dec_odds):
    try:
        val = float(dec_odds)
        return f"{val:.2f} ({round((1.0 / val) * 100)}%)" if val > 1.0 else ""
    except Exception:
        return ""

def sync_upcoming_odds(existing_map):
    sport_keys = ["boxing_boxing"]
    try:
        sp_res = requests.get(f"https://{ODDS_HOST}/v4/sports", params={"apiKey": ODDS_API_KEY}, timeout=15)
        if sp_res.status_code == 200:
            found_keys = [s["key"] for s in (sp_res.json() or []) if "boxing" in (s.get("key", "") + s.get("group", "")).lower() and s.get("active")]
            if found_keys:
                sport_keys = found_keys
            print(f"Active boxing sport keys: {sport_keys}")
    except Exception:
        pass
    raw_events = []
    for sk in sport_keys:
        res = requests.get(f"https://{ODDS_HOST}/v4/sports/{sk}/odds", params={"apiKey": ODDS_API_KEY, "regions": "uk,us,eu,au", "markets": "h2h", "oddsFormat": "decimal"}, timeout=20)
        print(f"Odds API ({sk}) status: {res.status_code} | Remaining credits: {res.headers.get('x-requests-remaining', '?')}")
        if res.status_code == 200:
            raw_events.extend(res.json() or [])
    cutoff_utc = datetime.now(timezone.utc) - timedelta(hours=2)
    existing_by_pair = {frozenset([normalize_name(r.get("fighter_a")), normalize_name(r.get("fighter_b"))]): r for r in existing_map.values() if (r.get("league_scope") or "GLOBAL") == "GLOBAL"}
    upserted = 0
    for ev in raw_events:
        fid, fa, fb, commence = ev.get("id"), (ev.get("home_team") or "").strip(), (ev.get("away_team") or "").strip(), ev.get("commence_time")
        if not (fid and fa and fb and commence):
            continue
        try:
            if datetime.fromisoformat(commence.replace("Z", "+00:00")) <= cutoff_utc:
                continue
        except Exception:
            continue
        prices_a = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fa and o.get("price")]
        prices_b = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fb and o.get("price")]
        pair_k = frozenset([normalize_name(fa), normalize_name(fb)])
        old_row = existing_map.get(fid) or existing_by_pair.get(pair_k) or {}
        if old_row.get("status") in ["FINISHED", "CANCELLED"]:
            continue
        target_id = old_row.get("id") or fid
        raw_title = (ev.get("sport_title") or "").strip()
        clean_ev = old_row.get("event_name") or (raw_title if raw_title.lower() not in ["", "boxing"] else "Pro Fight Night")
        clean_old_wt = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", old_row.get("weight_class") or "", flags=re.IGNORECASE).strip()
        payload = {"id": target_id, "event_name": clean_ev, "fighter_a": old_row.get("fighter_a") or fa, "fighter_b": old_row.get("fighter_b") or fb, "lock_time": old_row.get("lock_time") or commence, "status": old_row.get("status") or "OPEN", "league_scope": old_row.get("league_scope") or "GLOBAL", "odds_a": (calc_implied_pct(sum(prices_a) / len(prices_a)) if prices_a else "") or old_row.get("odds_a") or "", "odds_b": (calc_implied_pct(sum(prices_b) / len(prices_b)) if prices_b else "") or old_row.get("odds_b") or "", "record_a": old_row.get("record_a") or "", "record_b": old_row.get("record_b") or "", "weight_class": clean_old_wt, "title_info": old_row.get("title_info") or ""}
        supabase.table("fights").upsert(payload, on_conflict="id").execute()
        existing_map[target_id] = payload
        existing_by_pair[pair_k] = payload
        upserted += 1
    print(f"Synced {upserted} Odds API fights.")

def sync_external_bouts(existing_map, bouts_list, source_label="ESPN"):
    now_utc = datetime.now(timezone.utc)
    start_win, end_win = now_utc - timedelta(hours=4), now_utc + timedelta(days=90)
    existing_by_pair = {frozenset([normalize_name(r.get("fighter_a")), normalize_name(r.get("fighter_b"))]): r for r in existing_map.values() if (r.get("league_scope") or "GLOBAL") == "GLOBAL"}
    added, graded = 0, 0
    for eb in bouts_list:
        pair_k = frozenset([normalize_name(eb["fighter_a"]), normalize_name(eb["fighter_b"])])
        old_row = existing_map.get(eb["id"]) or existing_by_pair.get(pair_k)
        if old_row:
            if eb["completed"] and eb["winner"] and old_row.get("status") not in ["FINISHED", "CANCELLED"]:
                supabase.table("fights").update({"status": "FINISHED", "actual_winner": eb["winner"], "actual_method": eb["method"], "actual_round": eb["round"]}).eq("id", old_row["id"]).execute()
                graded += 1
            elif not eb["completed"] and old_row.get("status") == "OPEN":
                upd = {}
                if eb["record_a"] and not old_row.get("record_a"):
                    upd["record_a"] = eb["record_a"]
                if eb["record_b"] and not old_row.get("record_b"):
                    upd["record_b"] = eb["record_b"]
                if eb["weight_class"] and not old_row.get("weight_class"):
                    upd["weight_class"] = eb["weight_class"]
                if eb["title_info"] and not old_row.get("title_info"):
                    upd["title_info"] = eb["title_info"]
                if upd:
                    supabase.table("fights").update(upd).eq("id", old_row["id"]).execute()
        elif not eb["completed"]:
            try:
                dt_b = datetime.fromisoformat(eb["lock_time"].replace("Z", "+00:00"))
                if not (start_win <= dt_b <= end_win):
                    continue
            except Exception:
                continue
            payload = {"id": eb["id"], "event_name": eb["event_name"], "fighter_a": eb["fighter_a"], "fighter_b": eb["fighter_b"], "lock_time": eb["lock_time"], "status": "OPEN", "league_scope": "GLOBAL", "record_a": eb["record_a"], "record_b": eb["record_b"], "weight_class": eb["weight_class"], "title_info": eb["title_info"]}
            supabase.table("fights").upsert(payload, on_conflict="id").execute()
            existing_map[eb["id"]] = payload
            existing_by_pair[pair_k] = payload
            added += 1
    print(f"{source_label} Sync: added {added} extra bouts, graded {graded} completed bouts.")

if __name__ == "__main__":
    if supabase and ODDS_API_KEY:
        existing_map = {r["id"]: r for r in (supabase.table("fights").select("*").execute().data or [])}
        sync_upcoming_odds(existing_map)
        sync_external_bouts(existing_map, fetch_espn_bouts(), "ESPN")
        sync_external_bouts(existing_map, fetch_flashscore_bouts(), "Flashscore")
