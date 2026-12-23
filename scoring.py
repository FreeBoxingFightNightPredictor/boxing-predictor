import re
import math
import json
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import streamlit as st

ROUND_GROUP_MAP = {
    2: "Early (Rds 1–4)",
    6: "Mid (Rds 5–8)",
    10: "Late (Rds 9–12)",
}
ROUND_GROUP_PILLS = [
    "⚡ Early (1–4)",
    "🔥 Mid (5–8)",
    "🏁 Late (9–12)",
]

def round_num_to_group_code(r_val):
    try:
        rn = int(r_val)
    except Exception:
        return None
    if 1 <= rn <= 4:
        return 2
    if 5 <= rn <= 8:
        return 6
    if 9 <= rn <= 12:
        return 10
    return None

def format_round_group_label(r_val):
    gc = round_num_to_group_code(r_val)
    if gc in ROUND_GROUP_MAP:
        return ROUND_GROUP_MAP[gc]
    return f"Rd {r_val}" if r_val else ""

def is_double_points_fight(f_obj):
    ti = (f_obj.get("title_info") or "").upper()
    wc = (f_obj.get("weight_class") or "").upper()
    return "[2X]" in ti or "MAIN EVENT" in ti or "[2X]" in wc
def clean_title_text(raw_title):
    s = re.sub(r"\[2X\]", "", str(raw_title or ""), flags=re.IGNORECASE).strip()
    return s.strip("•- ").strip()

def format_uk_dual_odds(odds_val):
    raw = str(odds_val or "").strip()
    if not raw or raw.upper() in ("NONE", "NULL", "TBD", "N/A", "-"):
        return "Odds TBD"
    dec = None
    if "/" in raw:
        parts = raw.split("/", 1)
        try:
            num_in, den_in = float(parts[0].strip()), float(parts[1].strip())
            if den_in > 0 and num_in > 0:
                dec = (num_in / den_in) + 1.0
        except Exception:
            dec = None
    else:
        try:
            val = float(raw.replace("+", ""))
            if raw.startswith("+") and val > 0:
                dec = (val / 100.0) + 1.0
            elif val < 0:
                dec = (100.0 / abs(val)) + 1.0
            elif val > 1.0:
                dec = val
        except Exception:
            dec = None
    if not dec or dec <= 1.0:
        return "Odds TBD"
    frac_val = dec - 1.0
    best_num, best_den, best_err = 1, 1, 999.0
    for den in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20, 25, 33, 40, 50, 66, 100):
        num = max(1, round(frac_val * den))
        err = abs((num / den) - frac_val)
        if err < best_err:
            best_num, best_den, best_err = num, den, err
    g = math.gcd(best_num, best_den)
    return f"{best_num // g}/{best_den // g} ({dec:.2f})"
def is_locked(lock_time_str):
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= dt
    except Exception:
        return False

def format_fight_times(lock_time_str):
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        uk_dt = dt.astimezone(ZoneInfo("Europe/London"))
        et_dt = dt.astimezone(ZoneInfo("America/New_York"))
        return f"{uk_dt.strftime('%a %d %b • %H:%M')} UK / {et_dt.strftime('%I:%M %p').lstrip('0')} ET"
    except Exception:
        return str(lock_time_str or "")

def get_tiered_date_bucket(lock_time_str):
    uk_tz = ZoneInfo("Europe/London")
    now_uk = datetime.now(uk_tz)
    try:
        dt_uk = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt_uk.tzinfo is None:
            dt_uk = dt_uk.replace(tzinfo=timezone.utc)
        dt_uk = dt_uk.astimezone(uk_tz)
    except Exception:
        return "D-9999-12-31", "TBD", 9999999999

    if dt_uk.year > now_uk.year:
        return f"Y-{dt_uk.year}", f"📅 {dt_uk.year} Schedule", int(datetime(dt_uk.year, 1, 1, tzinfo=uk_tz).timestamp())
    if dt_uk.year == now_uk.year and dt_uk.month > now_uk.month:
        return f"M-{dt_uk.strftime('%Y-%m')}", f"🗓️ {dt_uk.strftime('%b %Y')}", int(datetime(dt_uk.year, dt_uk.month, 1, tzinfo=uk_tz).timestamp())
    if dt_uk.year < now_uk.year or (dt_uk.year == now_uk.year and dt_uk.month < now_uk.month):
        return f"M-{dt_uk.strftime('%Y-%m')}", f"📁 {dt_uk.strftime('%b %Y')}", int(datetime(dt_uk.year, dt_uk.month, 1, tzinfo=uk_tz).timestamp())
    return f"D-{dt_uk.strftime('%Y-%m-%d')}", dt_uk.strftime("%a %d %b"), int(dt_uk.timestamp())
def get_countdown_badge(lock_time_str, status="OPEN"):
    st_up = (status or "OPEN").upper()
    if st_up == "FINISHED":
        return "<span class='badge-pill' style='background:#064e3b;color:#a7f3d0;border:1px solid #10b981;'>✅ OFFICIAL</span>"
    if st_up == "CANCELLED":
        return "<span class='badge-pill' style='background:#1f2937;color:#9ca3af;border:1px solid #4b5563;'>🚫 VOID</span>"
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        diff = (dt - datetime.now(timezone.utc)).total_seconds()
        if diff <= 0:
            return "<span class='badge-pill' style='background:#7f1d1d;color:#fecaca;border:1px solid #ef4444;'>🔒 LOCKED</span>"
        hrs = int(diff // 3600)
        mins = int((diff % 3600) // 60)
        if hrs >= 48:
            return f"<span class='badge-pill' style='background:#1e293b;color:#cbd5e1;border:1px solid #475569;'>⏳ {hrs // 24}d {hrs % 24}h</span>"
        if hrs >= 1:
            return f"<span class='badge-pill' style='background:#451a03;color:#fde68a;border:1px solid #f59e0b;'>⏱️ {hrs}h {mins}m</span>"
        return f"<span class='badge-pill' style='background:#7f1d1d;color:#fde68a;border:1px solid #d4af37;'>🔔 {mins}m LEFT</span>"
    except Exception:
        return ""

def calculate_fight_points(pick_row, fight_row):
    if not fight_row or (fight_row.get("status") or "").upper() != "FINISHED":
        return 0, False
    act_w = (fight_row.get("actual_winner") or "").strip()
    act_m = (fight_row.get("actual_method") or "").strip()
    act_r = fight_row.get("actual_round")
    pk_w = (pick_row.get("pick_winner") or "").strip()
    pk_m = (pick_row.get("pick_method") or "").strip()
    pk_r = pick_row.get("pick_round")

    if not act_w or pk_w.lower() != act_w.lower():
        return 0, False

    mult = 2 if is_double_points_fight(fight_row) else 1
    if act_w.lower() == "draw":
        return 10 * mult, True

    pts = 5
    exact = False
    if pk_m and act_m and pk_m.lower() == act_m.lower():
        pts += 3
        if pk_m.lower() == "decision":
            exact = True
        elif pk_m.lower() == "ko/tko":
            pk_gc = round_num_to_group_code(pk_r)
            act_gc = round_num_to_group_code(act_r)
            if pk_gc is not None and act_gc is not None and pk_gc == act_gc:
                pts += 5
                exact = True
    return pts * mult, exact
def compute_player_summary(user_picks_list, fight_lookup):
    pts_tot, exact_tot, wins_tot, scored_tot, streak, best_streak = 0, 0, 0, 0, 0, 0
    ordered = sorted(user_picks_list, key=lambda x: str(fight_lookup.get(x["fight_id"], {}).get("lock_time") or ""))
    for p in ordered:
        f = fight_lookup.get(p["fight_id"])
        if not f or (f.get("status") or "").upper() != "FINISHED":
            continue
        scored_tot += 1
        pts, ex = calculate_fight_points(p, f)
        pts_tot += pts
        if pts > 0:
            wins_tot += 1
            exact_tot += 1 if ex else 0
            streak += 1
            best_streak = max(best_streak, streak)
        else:
            streak = 0
    acc = round((wins_tot / scored_tot) * 100) if scored_tot else 0
    return {"pts": pts_tot, "exact": exact_tot, "wins": wins_tot, "scored": scored_tot, "acc": acc, "streak": best_streak}

def render_crowd_bar(fight_row, all_picks):
    fp = [p for p in all_picks if p["fight_id"] == fight_row["id"]]
    if not fp:
        return
    tot = len(fp)
    ca = sum(1 for p in fp if p["pick_winner"] == fight_row["fighter_a"])
    cb = sum(1 for p in fp if p["pick_winner"] == fight_row["fighter_b"])
    pa, pb = round(ca * 100 / tot), round(cb * 100 / tot)
    pd_pct = max(0, 100 - pa - pb)
    st.markdown(f"<div style='font-size:10.5px;color:#94a3b8;display:flex;justify-content:space-between;margin-top:4px;'><span>🟥 {pa}%</span><span>🤝 {pd_pct}% ({tot} picks)</span><span>{pb}% 🟦</span></div><div style='display:flex;height:5px;border-radius:99px;overflow:hidden;background:#1e293b;margin-bottom:6px;'><div style='width:{pa}%;background:#dc2626;'></div><div style='width:{pd_pct}%;background:#64748b;'></div><div style='width:{pb}%;background:#2563eb;'></div></div>", unsafe_allow_html=True)

@st.cache_data(ttl=7200, show_spinner=False)
def fetch_live_boxing_odds():
    odds_map = {}
    hdrs = {"User-Agent": "Mozilla/5.0"}
    try:
        espn_u = "https://" + "site.api.espn." + "com/apis/site/v2/sports/boxing/scoreboard"
        with urllib.request.urlopen(urllib.request.Request(espn_u, headers=hdrs), timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for ev in data.get("events", []):
            for comp in ev.get("competitions", []):
                odds_l = comp.get("odds") or []
                comps = comp.get("competitors", [])
                if odds_l and len(comps) == 2:
                    o0 = odds_l[0]
                    n1 = (comps[0].get("athlete", {}).get("displayName") or "").strip().lower()
                    n2 = (comps[1].get("athlete", {}).get("displayName") or "").strip().lower()
                    ml1 = (o0.get("homeTeamOdds") or {}).get("moneyLine") or (o0.get("awayTeamOdds") or {}).get("moneyLine")
                    ml2 = (o0.get("awayTeamOdds") or {}).get("moneyLine") or (o0.get("homeTeamOdds") or {}).get("moneyLine")
                    if n1 and ml1:
                        odds_map[n1], odds_map[n1.split()[-1]] = str(ml1), str(ml1)
                    if n2 and ml2:
                        odds_map[n2], odds_map[n2.split()[-1]] = str(ml2), str(ml2)
    except Exception:
        pass
    try:
        dk_u = "https://" + "sportsbook-nash.draftkings." + "com/api/sportscontent/dkusnj/v1/leagues/42648/categories/487"
        with urllib.request.urlopen(urllib.request.Request(dk_u, headers=hdrs), timeout=6) as resp:
            dk = json.loads(resp.read().decode("utf-8"))
        for sel in dk.get("selections", []):
            lbl = (sel.get("label") or "").strip().lower()
            dec = sel.get("displayOdds", {}).get("decimal") or sel.get("trueOdds")
            if lbl and dec:
                odds_map.setdefault(lbl, str(dec))
                odds_map.setdefault(lbl.split()[-1], str(dec))
    except Exception:
        pass
    return odds_map

def lookup_fighter_odds(fighter_name, db_odds_val, live_odds_map):
    if db_odds_val and str(db_odds_val).strip().upper() not in ("", "NONE", "NULL", "TBD", "N/A", "-"):
        return format_uk_dual_odds(db_odds_val)
    fn = (fighter_name or "").strip().lower()
    if not fn or not live_odds_map:
        return "Odds TBD"
    hit = live_odds_map.get(fn) or live_odds_map.get(fn.split()[-1])
    return format_uk_dual_odds(hit) if hit else "Odds TBD"
