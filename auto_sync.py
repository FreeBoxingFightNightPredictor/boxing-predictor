import os
import re
import hashlib
import requests
from playwright.sync_api import sync_playwright
from datetime import datetime, timezone, timedelta
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None

ODDS_HOST = "api." + "the-odds-api." + "com"
WIKI_HOST = "en." + "wikipedia." + "org"
ESPN_API_HOST = "site." + "api." + "espn." + "com"
BOXLIVE_HOST = "box" + ".live"
TAPOLOGY_HOST = "www." + "tapology." + "com"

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

MONTH_MAP = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}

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
def parse_flexible_date(text, default_year):
    clean = re.sub(r"\[[^\]]+\]", "", text or "").strip()
    m1 = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,\s*(\d{4}))?", clean, flags=re.IGNORECASE)
    if m1:
        mon = MONTH_MAP[m1.group(1)[:3].lower()]
        day = int(m1.group(2))
        yr = int(m1.group(3)) if m1.group(3) else default_year
        try:
            return datetime(yr, mon, day, 20, 0, tzinfo=timezone.utc)
        except Exception:
            pass
    m2 = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*(?:\s+(\d{4}))?", clean, flags=re.IGNORECASE)
    if m2:
        day = int(m2.group(1))
        mon = MONTH_MAP[m2.group(2)[:3].lower()]
        yr = int(m2.group(3)) if m2.group(3) else default_year
        try:
            return datetime(yr, mon, day, 20, 0, tzinfo=timezone.utc)
        except Exception:
            pass
    return None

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
def fetch_boxlive_bouts():
    bouts, seen_pairs, now_utc = [], set(), datetime.now(timezone.utc)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36")
            page.route("**/*", lambda route: route.abort() if route.request.resource_type in ["image", "stylesheet", "font", "media"] else route.continue_())
            page.goto(f"https://{BOXLIVE_HOST}/upcoming-fights-schedule/", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(2500)
            body_txt = page.inner_text("body")
            browser.close()
        ringwalk_by_day = {rw.group(1)[:10]: rw.group(1) for rw in re.finditer(r"Estimated Ringwalk:\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)", body_txt)}
        weight_by_pair = {}
        lines = [ln.strip() for ln in body_txt.splitlines() if ln.strip()]
        for i, ln in enumerate(lines):
            if ln.lower() == "vs" and 0 < i < len(lines) - 1:
                pk = frozenset([normalize_name(lines[i - 1]), normalize_name(lines[i + 1])])
                w_c, t_i = extract_weight_and_titles(" ".join(lines[i + 2:i + 5]))
                if w_c or t_i:
                    weight_by_pair[pk] = (w_c, t_i)
        cur_dt, cur_venue = None, "Pro Fight Night"
        for ln in lines:
            d_chk = parse_flexible_date(ln, now_utc.year)
            if d_chk and len(ln) < 40 and "," in ln:
                cur_dt = d_chk.replace(year=d_chk.year + 1) if d_chk < now_utc - timedelta(days=1) else d_chk
                cur_venue = "Pro Fight Night"
                continue
            if cur_dt and any(v in ln.lower() for v in ["arena", "stadium", "hall", "centre", "center", "dome", "palace", "casino", "hotel", "forum"]) and len(ln) < 85 and "vs" not in ln.lower():
                cur_venue = ln
                continue
            clean_ln = re.sub(r"^[\-\•\*]\s*", "", ln)
            if cur_dt and re.search(r"\bvs\.?\b", clean_ln, flags=re.IGNORECASE) and len(clean_ln) < 75:
                parts = re.split(r"\bvs\.?\b", clean_ln, maxsplit=1, flags=re.IGNORECASE)
                fa, fb = re.sub(r"\s+(?:II|III|IV|2|3)$", "", parts[0].strip()), re.sub(r"\s+(?:II|III|IV|2|3)$", "", parts[1].strip())
                pk = frozenset([normalize_name(fa), normalize_name(fb)])
                if 2 <= len(fa) <= 35 and 2 <= len(fb) <= 35 and pk not in seen_pairs:
                    seen_pairs.add(pk)
                    day_k = cur_dt.strftime("%Y-%m-%d")
                    lock_iso = ringwalk_by_day.get(day_k, cur_dt.isoformat())
                    w_cls, t_inf = weight_by_pair.get(pk, ("", ""))
                    bid = "boxlive-" + hashlib.md5(f"{day_k}-{normalize_name(fa)}-{normalize_name(fb)}".encode()).hexdigest()[:14]
                    bouts.append({"id": bid, "event_name": cur_venue, "fighter_a": fa, "fighter_b": fb, "record_a": "", "record_b": "", "weight_class": w_cls, "title_info": t_inf, "lock_time": lock_iso, "completed": False, "winner": "", "method": "", "round": None})
    except Exception as e:
        print(f"Box.Live Playwright error: {e}")
    print(f"Box.Live parsed {len(bouts)} bouts.")
    return bouts

def fetch_tapology_bouts():
    bouts, seen_pairs, now_utc = [], set(), datetime.now(timezone.utc)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36")
            page.route("**/*", lambda route: route.abort() if route.request.resource_type in ["image", "stylesheet", "font", "media"] else route.continue_())
            page.goto(f"https://{TAPOLOGY_HOST}/fightcenter?sport=boxing", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(2500)
            ev_links = page.eval_on_selector_all("a[href*='/fightcenter/events/']", "els => [...new Set(els.map(e => e.href))].slice(0, 14)")
            for url in ev_links:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(1200)
                    txt = page.inner_text("body")
                    ev_title = (page.title().split("|")[0] or "Pro Fight Night").strip()
                    d_match = parse_flexible_date(txt[:1500], now_utc.year)
                    if not d_match:
                        continue
                    for m in re.finditer(r"([A-Z][a-zA-Z\u00C0-\u017F'\-\. ]{2,32})\s+vs\.?\s+([A-Z][a-zA-Z\u00C0-\u017F'\-\. ]{2,32})", txt):
                        fa, fb = m.group(1).strip(), m.group(2).strip()
                        pk = frozenset([normalize_name(fa), normalize_name(fb)])
                        if len(fa) < 3 or len(fb) < 3 or pk in seen_pairs:
                            continue
                        seen_pairs.add(pk)
                        w_cls, t_inf = extract_weight_and_titles(txt[m.end():m.end() + 180])
                        bid = "tap-" + hashlib.md5(f"{d_match.strftime('%Y-%m-%d')}-{normalize_name(fa)}-{normalize_name(fb)}".encode()).hexdigest()[:14]
                        bouts.append({"id": bid, "event_name": ev_title, "fighter_a": fa, "fighter_b": fb, "record_a": "", "record_b": "", "weight_class": w_cls, "title_info": t_inf, "lock_time": d_match.isoformat(), "completed": False, "winner": "", "method": "", "round": None})
                except Exception:
                    continue
            browser.close()
    except Exception as e:
        print(f"Tapology Playwright error: {e}")
    print(f"Tapology parsed {len(bouts)} bouts.")
    return bouts
def fetch_wiki_schedule_rows():
    schedule_rows = []
    cur_year = datetime.now(timezone.utc).year
    url = f"https://{WIKI_HOST}/w/api.php"
    headers = {"User-Agent": "BoxingFightNightPredictor/1.0 (https://streamlit.app; freeboxingfightnightpredictor@gmail.com)"}
    event_pages = []
    for target_year in [cur_year, cur_year + 1]:
        try:
            res = requests.get(url, params={"action": "parse", "page": f"{target_year}_in_boxing", "prop": "text", "redirects": 1, "format": "json"}, headers=headers, timeout=15)
            data = res.json() if res.status_code == 200 else {}
            html = data.get("parse", {}).get("text", {}).get("*", "")
            print(f"Wikipedia API ({target_year}) status: {res.status_code} | HTML len: {len(html)}")
            if not html:
                continue
            last_dt, last_venue, last_tv = None, "", ""
            for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.DOTALL | re.IGNORECASE):
                raw_cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.DOTALL | re.IGNORECASE)
                cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in raw_cells]
                if len(cells) < 3:
                    continue
                row_joined = " | ".join(cells)
                dt_found = next((parse_flexible_date(c, target_year) for c in cells[:2] if parse_flexible_date(c, target_year)), None)
                if dt_found:
                    last_dt = dt_found
                tv_found = next((lbl for kw, lbl in [("dazn", "DAZN UK"), ("tnt sports", "TNT Sports"), ("sky sports", "Sky Sports"), ("prime video", "Prime Video"), ("amazon", "Prime Video"), ("espn", "ESPN / Sky Sports"), ("netflix", "Netflix"), ("bbc", "BBC Sport"), ("channel 5", "Channel 5"), ("itv", "ITV")] if kw in row_joined.lower()), "")
                if tv_found:
                    last_tv = tv_found
                ven_found = next((re.sub(r"\[[^\]]+\]", "", c).strip() for c in cells if any(v in c.lower() for v in ["arena", "stadium", "hall", "centre", "center", "garden", "kingdom", "riyadh", "london", "manchester", "las vegas", "new york"]) and len(c) <= 65 and "vs" not in c.lower()), "")
                if ven_found:
                    last_venue = ven_found
                for rc in raw_cells:
                    if "vs" in rc.lower():
                        for slug in re.findall(r'href="/wiki/([^"#]+)"', rc):
                            if ":" not in slug and slug not in [p[0] for p in event_pages]:
                                event_pages.append((slug, last_dt, tv_found or last_tv, ven_found or last_venue))
                weight_cls, title_info = extract_weight_and_titles(row_joined)
                bout_cell = next((c for c in cells if re.search(r"\b(vs\.?|def\.?)\b", c, flags=re.IGNORECASE)), "")
                schedule_rows.append({"text": f" {normalize_name(row_joined)} ", "bout": bout_cell, "dt": last_dt, "broadcaster": tv_found or last_tv, "venue": ven_found or last_venue, "weight": weight_cls, "title": title_info})
        except Exception as e:
            print(f"Wikipedia API ({target_year}) error: {e}")

    for slug, ev_dt, ev_tv, ev_ven in event_pages[:20]:
        try:
            ev_res = requests.get(url, params={"action": "parse", "page": slug, "prop": "text", "redirects": 1, "format": "json"}, headers=headers, timeout=12)
            ev_html = ev_res.json().get("parse", {}).get("text", {}).get("*", "") if ev_res.status_code == 200 else ""
            for erow in re.findall(r"<tr[^>]*>(.*?)</tr>", ev_html, flags=re.DOTALL | re.IGNORECASE):
                ecells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", erow, flags=re.DOTALL | re.IGNORECASE)]
                ejoined = " | ".join(ecells)
                if not re.search(r"\b(vs\.?|def\.?)\b", ejoined, flags=re.IGNORECASE):
                    continue
                ew, et = extract_weight_and_titles(ejoined)
                ebout = next((c for c in ecells if re.search(r"\b(vs\.?|def\.?)\b", c, flags=re.IGNORECASE)), "")
                schedule_rows.insert(0, {"text": f" {normalize_name(ejoined)} ", "bout": ebout, "dt": ev_dt, "broadcaster": ev_tv, "venue": ev_ven, "weight": ew, "title": et})
        except Exception:
            continue
    print(f"Wikipedia parsed {len(schedule_rows)} schedule rows.")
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
    card_broadcasters, parsed_events = {}, []
    for ev in raw_events:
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
    upserted = 0
    for ev, fid, fa, fb, commence, date_key, ev_enr, w_enr, t_enr in parsed_events:
        prices_a = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fa and o.get("price")]
        prices_b = [float(o["price"]) for bm in ev.get("bookmakers", []) for m in bm.get("markets", []) if m.get("key") == "h2h" for o in m.get("outcomes", []) if o.get("name") == fb and o.get("price")]
        pair_k = frozenset([normalize_name(fa), normalize_name(fb)])
        old_row = existing_map.get(fid) or existing_by_pair.get(pair_k) or {}
        if old_row.get("status") in ["FINISHED", "CANCELLED"]:
            continue
        target_id = old_row.get("id") or fid
        old_ev = old_row.get("event_name") or ""
        final_event = old_ev if (old_ev and any(k in old_ev.lower() for k in ["dazn", "sky", "tnt", "prime", "matchroom", "queensberry", "boxxer", "netflix"])) else (ev_enr if "📺" in ev_enr else card_broadcasters.get(date_key, ev_enr))
        clean_old_wt = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", old_row.get("weight_class") or "", flags=re.IGNORECASE).strip()
        payload = {"id": target_id, "event_name": final_event, "fighter_a": old_row.get("fighter_a") or fa, "fighter_b": old_row.get("fighter_b") or fb, "lock_time": old_row.get("lock_time") or commence, "status": old_row.get("status") or "OPEN", "league_scope": old_row.get("league_scope") or "GLOBAL", "odds_a": (calc_implied_pct(sum(prices_a) / len(prices_a)) if prices_a else "") or old_row.get("odds_a") or "", "odds_b": (calc_implied_pct(sum(prices_b) / len(prices_b)) if prices_b else "") or old_row.get("odds_b") or "", "record_a": old_row.get("record_a") or "", "record_b": old_row.get("record_b") or "", "weight_class": clean_old_wt or w_enr, "title_info": old_row.get("title_info") or t_enr}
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
def sync_wiki_undercards(existing_map, schedule_rows):
    now_utc = datetime.now(timezone.utc)
    start_win, end_win = now_utc - timedelta(hours=4), now_utc + timedelta(days=90)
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

def sync_wiki_results(existing_map, schedule_rows):
    now_utc, graded = datetime.now(timezone.utc), 0
    for fid, row in existing_map.items():
        if row.get("status") in ["FINISHED", "CANCELLED"] or (row.get("league_scope") or "GLOBAL") != "GLOBAL":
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
                rd_m = re.search(r"\b(?:ko|tko|rtd)\s+0?([1-9]|1[0-2])\b", txt)
                rd_num = int(rd_m.group(1)) if (method == "KO/TKO" and rd_m) else None
                supabase.table("fights").update({"status": "FINISHED", "actual_winner": winner, "actual_method": method, "actual_round": rd_num}).eq("id", fid).execute()
                graded += 1
                break
    print(f"Auto-graded {graded} completed fights from Wikipedia.")

if __name__ == "__main__":
    if supabase and ODDS_API_KEY:
        existing_map = {r["id"]: r for r in (supabase.table("fights").select("*").execute().data or [])}
        schedule_rows = fetch_wiki_schedule_rows()
        espn_bouts = fetch_espn_bouts()
        boxlive_bouts = fetch_boxlive_bouts()
        tapology_bouts = fetch_tapology_bouts()
        sync_upcoming_odds(existing_map, schedule_rows)
        sync_external_bouts(existing_map, espn_bouts, "ESPN")
        sync_external_bouts(existing_map, boxlive_bouts, "Box.Live")
        sync_external_bouts(existing_map, tapology_bouts, "Tapology")
        sync_wiki_undercards(existing_map, schedule_rows)
        sync_wiki_results(existing_map, schedule_rows)
