import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import streamlit as st

ROUND_GROUP_MAP = {2: "Early (Rds 1–4)", 6: "Mid (Rds 5–8)", 10: "Late (Rds 9–12)"}
ROUND_GROUP_PILLS = ["⚡ Early (Rds 1–4)", "🔥 Mid (Rds 5–8)", "🏁 Late (Rds 9–12)"]


def round_num_to_group_code(r_val):
    if r_val is None:
        return None
    try:
        r = int(r_val)
        return 2 if r <= 4 else (6 if r <= 8 else 10)
    except Exception:
        return None


def format_round_group_label(r_val):
    gc = round_num_to_group_code(r_val)
    return ROUND_GROUP_MAP.get(gc, f"Rd {r_val}") if gc else ""


def is_double_points_fight(fight):
    return "[2X]" in str((fight or {}).get("title_info") or "").upper()


def clean_title_text(title_str):
    return re.sub(r"\s*\[2X\]\s*", "", str(title_str or ""), flags=re.IGNORECASE).strip()


def format_uk_dual_odds(odds_str):
    s = str(odds_str or "").strip()
    if not s or s.upper() == "TBC":
        return "Odds TBC"
    if "(" in s:
        return s
    try:
        if "/" in s:
            num, den = map(float, s.split("/"))
            dec = round((num / den) + 1.0, 2)
            return f"{s} ({dec:.2f})"
        dec = float(s)
        if dec > 1.0:
            frac = f"{round(dec - 1.0, 2)}/1".replace(".0/1", "/1")
            return f"{frac} ({dec:.2f})"
    except Exception:
        pass
    return s


def is_locked(lock_time_str):
    if not lock_time_str:
        return False
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= dt
    except Exception:
        return False


def format_fight_times(lock_time_str):
    if not lock_time_str:
        return "Time TBC"
    try:
        dt_utc = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        return f"{dt_utc.astimezone(ZoneInfo('Europe/London')).strftime('%a %d %b, %I:%M %p')} UK"
    except Exception:
        return str(lock_time_str)


def get_tiered_date_bucket(lock_time_str):
    if not lock_time_str:
        return "Y-9999", "TBC", datetime.max.replace(tzinfo=timezone.utc)
    try:
        dt_utc = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        dt_uk = dt_utc.astimezone(ZoneInfo("Europe/London"))
        now_uk = datetime.now(ZoneInfo("Europe/London"))
        if dt_uk.year < now_uk.year:
            return f"Y-{dt_uk.year}", f"📁 {dt_uk.year}", dt_utc
        if (dt_uk.year, dt_uk.month) < (now_uk.year, now_uk.month):
            return f"M-{dt_uk.strftime('%Y-%m')}", f"📂 {dt_uk.strftime('%b %Y')}", dt_utc
        return f"D-{dt_uk.strftime('%Y-%m-%d')}", dt_uk.strftime("%a %d %b"), dt_utc
    except Exception:
        return "Y-9999", str(lock_time_str)[:10], datetime.max.replace(tzinfo=timezone.utc)


def get_countdown_badge(lock_time_str, status="OPEN"):
    if status == "CANCELLED":
        return "<span class='badge-pill' style='background:#1f2937; color:#cbd5e1;'>🚫 CANCELLED</span>"
    if status == "FINISHED":
        return "<span class='badge-pill' style='background:#064e3b; color:#6ee7b7;'>✅ FINAL</span>"
    if not lock_time_str:
        return "<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ UPCOMING</span>"
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        diff = (dt - datetime.now(timezone.utc)).total_seconds()
        if diff <= 0:
            if diff <= -28800:
                return "<span class='badge-pill' style='background:#1f2937; color:#e5e7eb;'>⏳ AWAITING RESULT</span>"
            return "<span class='badge-pill' style='background:#7f1d1d; color:#fecdd3;'>🔒 LOCKED</span>"
        mins = int(diff // 60)
        hrs, rem_m = mins // 60, mins % 60
        if hrs >= 48:
            return f"<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ {hrs // 24}d {hrs % 24}h</span>"
        if hrs >= 1:
            return f"<span class='badge-pill' style='background:#451a03; color:#fde68a;'>⏰ {hrs}h {rem_m}m</span>"
        return f"<span class='badge-pill' style='background:#7f1d1d; color:#fecdd3;'>🔥 {max(1, rem_m)}m left!</span>"
    except Exception:
        return "<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ OPEN</span>"


def calculate_fight_points(pick, fight):
    if not fight or fight.get("status") != "FINISHED":
        return 0, False
    mult = 2 if is_double_points_fight(fight) else 1
    act_w = fight.get("actual_winner")
    act_m = fight.get("actual_method")
    act_r = fight.get("actual_round")
    p_w = pick.get("pick_winner")
    p_m = pick.get("pick_method")
    p_r = pick.get("pick_round")
    if act_w == "Draw":
        return (15 * mult, True) if p_w == "Draw" else (0, False)
    if p_w != act_w:
        return 0, False
    pts = 5
    if p_m in [None, "Winner", "Winner Only"]:
        return pts * mult, False
    if act_m == "Decision" and p_m == "Decision":
        return 8 * mult, True
    if act_m == "KO/TKO" and p_m == "KO/TKO":
        pts += 3
        p_grp = round_num_to_group_code(p_r)
        a_grp = round_num_to_group_code(act_r)
        if p_grp is not None and a_grp is not None and p_grp == a_grp:
            return (pts + 5) * mult, True
    return pts * mult, False


def compute_player_summary(rows, fight_lookup):
    pts, exact, wins, scored, streak, best = 0, 0, 0, 0, 0, 0
    for p in sorted(rows, key=lambda x: str(fight_lookup.get(x["fight_id"], {}).get("lock_time", ""))):
        f = fight_lookup.get(p["fight_id"], {})
        if (f.get("status") or "").upper() == "FINISHED":
            scored += 1
            fp, ex = calculate_fight_points(p, f)
            pts += fp
            exact += 1 if ex else 0
            if fp > 0:
                wins += 1
                streak += 1
                best = max(best, streak)
            else:
                streak = 0
    return {
        "pts": pts,
        "exact": exact,
        "wins": wins,
        "scored": scored,
        "acc": round(100 * wins / scored) if scored else 0,
        "streak": best,
    }


def render_crowd_bar(fight, all_picks):
    fp = [p for p in all_picks if p["fight_id"] == fight["id"]]
    tot = len(fp)
    if tot == 0:
        st.caption("📊 Crowd: Be the first to tap a winner!")
        return
    ca = sum(1 for p in fp if p["pick_winner"] == fight["fighter_a"])
    cb = sum(1 for p in fp if p["pick_winner"] == fight["fighter_b"])
    pa = round(100 * ca / tot)
    pb = round(100 * cb / tot)
    pd_pct = max(0, 100 - pa - pb)
    ko_c = sum(1 for p in fp if p.get("pick_method") == "KO/TKO")
    dec_c = sum(1 for p in fp if p.get("pick_method") == "Decision")
    ko_p = round(100 * ko_c / max(1, ko_c + dec_c)) if (ko_c + dec_c) else 0
    st.markdown(
        f"<div style='font-size:11.5px; color:#cbd5e1; margin:2px 0 4px 0;'>📊 <strong>Crowd ({tot}):</strong> 🟥 <strong>{pa}%</strong> • 🟦 <strong>{pb}%</strong> • 💥 {ko_p}% KO</div>"
        f"<div style='display:flex; height:6px; border-radius:6px; overflow:hidden; background:#181d2b; margin-bottom:6px;'>"
        f"<div style='width:{pa}%; background:#9f1239;'></div><div style='width:{pd_pct}%; background:#4b5563;'></div><div style='width:{pb}%; background:#1d4ed8;'></div></div>",
        unsafe_allow_html=True,
    )
