import io
import os
import uuid
import random
import string
import hashlib
import smtplib
import threading
import urllib.parse
import qrcode
import requests
import streamlit as st
import pandas as pd
from email.message import EmailMessage
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw
from supabase import create_client
from better_profanity import profanity
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors

st.set_page_config(page_title="Free Boxing Fight Night Predictor", page_icon="🥊", layout="wide")
profanity.load_censor_words()
css_styles = (
    "<style>"
    "#MainMenu {visibility: hidden;} header {visibility: hidden;} footer {visibility: hidden;}"
    "div[data-testid='stVerticalBlockBorderWrapper'] {border-radius: 12px; border-color: rgba(255,255,255,0.15);}"
    ".promo-box {background: linear-gradient(135deg, #1e1e26 0%, #2a1818 100%); border: 1px solid #d97706; border-radius: 10px; padding: 14px 18px; margin: 12px 0;}"
    ".promo-box a {color: #fbbf24; font-weight: 700; text-decoration: none;}"
    ".invite-hero {background: linear-gradient(135deg, #14261c 0%, #1e293b 100%); border: 2px solid #22c55e; border-radius: 12px; padding: 18px 22px; margin-bottom: 16px;}"
    ".crowd-bar {display: flex; height: 10px; border-radius: 6px; overflow: hidden; margin: 6px 0 10px 0; background: #334155;}"
    ".badge-pill {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; margin-bottom: 6px;}"
    ".watch-bar {background: rgba(30, 41, 59, 0.75); border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 8px; padding: 6px 12px; margin: 4px 0 8px 0; font-size: 13px;}"
    ".watch-bar a {color: #38bdf8; font-weight: 700; text-decoration: none;}"
    "</style>"
)
st.markdown(css_styles, unsafe_allow_html=True)

def get_secret(key, default=""):
    try:
        return str(st.secrets[key]).strip()
    except Exception:
        return str(os.environ.get(key, default)).strip()

SUPABASE_URL, SUPABASE_KEY = get_secret("SUPABASE_URL").rstrip("/"), get_secret("SUPABASE_KEY")
ADMIN_PASSWORD, APP_SHARE_URL, TIP_JAR_URL = get_secret("ADMIN_PASSWORD", "RING2026"), get_secret("APP_SHARE_URL", "https://streamlit.app").rstrip("/"), get_secret("TIP_JAR_URL", "")
AFFILIATE_TITLE, AFFILIATE_TEXT, AFFILIATE_URL = get_secret("AFFILIATE_TITLE", ""), get_secret("AFFILIATE_TEXT", ""), get_secret("AFFILIATE_URL", "")
AMAZON_TITLE, AMAZON_TEXT, AMAZON_URL = get_secret("AMAZON_TITLE", ""), get_secret("AMAZON_TEXT", ""), get_secret("AMAZON_URL", "")
DAZN_AFFILIATE_URL, PRIME_VIDEO_URL, NOW_SPORTS_URL, TNT_SPORTS_URL = get_secret("DAZN_AFFILIATE_URL", ""), get_secret("PRIME_VIDEO_URL", ""), get_secret("NOW_SPORTS_URL", ""), get_secret("TNT_SPORTS_URL", "")
NOTIFY_EMAIL, GMAIL_APP_PASSWORD = get_secret("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com"), get_secret("GMAIL_APP_PASSWORD", "").replace(" ", "")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None
def send_admin_alert_email(subject, body_text):
    if not (NOTIFY_EMAIL and GMAIL_APP_PASSWORD):
        return
    def _worker():
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = NOTIFY_EMAIL
            msg["To"] = NOTIFY_EMAIL
            msg.set_content(body_text)
            with smtplib.SMTP_SSL("smtp." + "gmail.com", 465, timeout=10) as smtp:
                smtp.login(NOTIFY_EMAIL, GMAIL_APP_PASSWORD)
                smtp.send_message(msg)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()

def hash_pw(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest() if password else ""

def normalize_recovery(word):
    return word.strip().lower() if word else ""

def pack_pin_and_recovery(password, recovery_word=""):
    pw_h = hash_pw(password)
    rec_norm = normalize_recovery(recovery_word)
    return f"{pw_h}|{hash_pw(rec_norm)}" if rec_norm else pw_h

def unpack_pin_and_recovery(stored_val):
    if not stored_val:
        return "", ""
    if "|" in stored_val:
        parts = stored_val.split("|", 1)
        return parts[0], parts[1]
    return stored_val, ""
def check_pw(plain_pw, stored_val):
    if not stored_val or stored_val == "0000":
        return True
    stored_pw_hash, _ = unpack_pin_and_recovery(stored_val)
    return hash_pw(plain_pw) == stored_pw_hash or plain_pw == stored_pw_hash

def check_recovery_word(plain_word, stored_val):
    if not plain_word or not stored_val:
        return False
    _, stored_rec_hash = unpack_pin_and_recovery(stored_val)
    return bool(stored_rec_hash) and hash_pw(normalize_recovery(plain_word)) == stored_rec_hash

def has_recovery_set(stored_val):
    _, stored_rec_hash = unpack_pin_and_recovery(stored_val)
    return bool(stored_rec_hash)

def generate_invite_code():
    chars = string.ascii_uppercase + string.digits
    return "BOX-" + "".join(random.choices(chars, k=6))

def build_local_invite_link(league_name, invite_code):
    base = APP_SHARE_URL.split("?")[0].rstrip("/")
    params = urllib.parse.urlencode({"embed": "true", "league": league_name.strip().upper(), "code": invite_code.strip().upper()})
    return f"{base}/?{params}"

def build_whatsapp_url(message):
    params = urllib.parse.urlencode({"text": message})
    return "https://" + ".".join(["api", "whatsapp", "com"]) + "/send?" + params

def build_social_urls(message, target_url):
    q_txt = urllib.parse.urlencode({"text": message})
    q_fb = urllib.parse.urlencode({"u": target_url, "quote": message})
    q_tg = urllib.parse.urlencode({"url": target_url, "text": message})
    x_url = "https://" + ".".join(["twitter", "com"]) + "/intent/tweet?" + q_txt
    fb_url = "https://" + ".".join(["www", "facebook", "com"]) + "/sharer/sharer.php?" + q_fb
    tg_url = "https://" + ".".join(["t", "me"]) + "/share/url?" + q_tg
    return x_url, fb_url, tg_url
@st.cache_data(ttl=3600, show_spinner=False)
def generate_qr_png_bytes(target_url, box_size=12, league_name="", prize_note=""):
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=box_size, border=2)
    qr.add_data(target_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    if not league_name:
        buf = io.BytesIO()
        qr_img.save(buf, format="PNG")
        return buf.getvalue()
    qw, qh = qr_img.size
    pad_top, pad_bot = 54, (64 if prize_note else 38)
    card = Image.new("RGB", (qw + 40, qh + pad_top + pad_bot), "#111827")
    draw = ImageDraw.Draw(card)
    draw.text((20, 14), f"🥊 {league_name}", fill="#fbbf24")
    draw.text((20, 34), "Scan to join Fight Night Predictor (100% Free)", fill="#e5e7eb")
    card.paste(qr_img, (20, pad_top))
    if prize_note:
        short_p = prize_note[:46] + ("..." if len(prize_note) > 46 else "")
        draw.text((20, pad_top + qh + 12), f"🏆 {short_p}", fill="#4ade80")
        draw.text((20, pad_top + qh + 34), "Handled offline by host • 18+", fill="#9ca3af")
    else:
        draw.text((20, pad_top + qh + 12), "100% Free to Play • 18+", fill="#9ca3af")
    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()
@st.cache_data(ttl=3600, show_spinner=False)
def generate_a4_poster_pdf(league_name, invite_code, invite_url, prize_note=""):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#111827"))
    c.rect(0, h - 148, w, 148, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#fbbf24"))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(w / 2, h - 34, "100% FREE TO PLAY  •  OFFICIAL FIGHT NIGHT PREDICTOR")
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 25)
    c.drawCentredString(w / 2, h - 68, "WHO WINS TONIGHT?")
    c.setFillColor(colors.HexColor("#e5e7eb"))
    c.setFont("Helvetica", 12)
    c.drawCentredString(w / 2, h - 94, f"Join our live Fight Night League: {league_name}")
    if prize_note:
        c.setFillColor(colors.HexColor("#4ade80"))
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(w / 2, h - 122, f"🏆 PRIZE / BRAGGING RIGHTS: {prize_note[:65]} (Handled offline by host)")
    qr_img = ImageReader(io.BytesIO(generate_qr_png_bytes(invite_url, box_size=14)))
    c.setStrokeColor(colors.HexColor("#d97706"))
    c.setLineWidth(2)
    c.roundRect((w - 230) / 2, h - 405, 230, 230, 12, stroke=1, fill=0)
    c.drawImage(qr_img, (w - 210) / 2, h - 395, width=210, height=210)
    c.setFillColor(colors.HexColor("#111827"))
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(w / 2, h - 430, "SCAN CAMERA TO ENTER INSTANTLY")
    c.setFont("Helvetica", 11)
    c.drawCentredString(w / 2, h - 450, f"Manual Join  |  League: {league_name}   •   Code: {invite_code}")
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(w / 2, h - 488, "HOW POINTS ARE SCORED")
    cards = [("5 PTS", "Correct Winner"), ("+3 PTS", "Exact Method (KO / Dec)"), ("+5 PTS", "Exact KO Round (1-12)"), ("15 PTS", "Exact Draw")]
    for idx, (pts_lbl, desc_lbl) in enumerate(cards):
        bx = 42 + idx * 130
        c.setFillColor(colors.HexColor("#f3f4f6"))
        c.roundRect(bx, h - 562, 120, 60, 8, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#b45309"))
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(bx + 60, h - 530, pts_lbl)
        c.setFillColor(colors.HexColor("#374151"))
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(bx + 60, h - 548, desc_lbl)
    c.setFillColor(colors.HexColor("#111827"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, h - 600, "4 Quick Steps to Play:")
    c.setFont("Helvetica", 10.5)
    for i, s_txt in enumerate(["1. Scan the QR code above with your phone camera.", "2. Pick a Player Nickname and 6+ character password.", "3. Lock in your picks before ringwalk (auto-locks at bell).", "4. Check the live Leaderboard as results come in!"]):
        c.drawString(55, h - 622 - (i * 20), s_txt)
    c.setFillColor(colors.HexColor("#6b7280"))
    c.setFont("Helvetica", 8.5)
    c.drawCentredString(w / 2, 34, "100% Free to Play • Any group prizes handled offline by host. Entertainment purposes only. 18+ | GambleAware.org")
    c.showPage()
    c.save()
    return buf.getvalue()
def render_local_invite_kit(league_name, invite_code, key_suffix="default", prize_note=""):
    invite_url = build_local_invite_link(league_name, invite_code)
    png_bytes = generate_qr_png_bytes(invite_url, box_size=12, league_name=league_name, prize_note=prize_note)
    pdf_bytes = generate_a4_poster_pdf(league_name, invite_code, invite_url, prize_note=prize_note)
    prize_line = f"\n🏆 Prize / Bragging Rights: {prize_note} (handled offline by host)" if prize_note else ""
    invite_msg = f"🥊 You're invited to my Boxing Fight Night Predictor: {league_name}!{prize_line}\n👉 Tap the link to create your nickname & pick your winners (100% Free):\n{invite_url}"
    wa_url = build_whatsapp_url(invite_msg)
    x_url, fb_url, tg_url = build_social_urls(invite_msg, invite_url)
    q_col1, q_col2 = st.columns([1, 2.2])
    with q_col1:
        st.image(png_bytes, caption=f"Scan to join {league_name}", width=220)
        st.download_button(label="📥 Download QR Card (.png)", data=png_bytes, file_name=f"{league_name.lower()}-boxing-qr.png", mime="image/png", use_container_width=True, key=f"dl_qr_{league_name}_{key_suffix}")
        st.download_button(label="🖨️ Printable A4 Poster (.pdf)", data=pdf_bytes, file_name=f"{league_name.lower()}-fight-night-poster.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{league_name}_{key_suffix}")
    with q_col2:
        st.markdown(f"**One-Tap Direct Invite Link** (auto-connects to `{league_name}`):")
        st.code(invite_url, language="text")
        st.markdown("**Ready-to-Send Group & Social Invite Message:**")
        st.code(invite_msg, language="text")
        s1, s2 = st.columns(2)
        s1.link_button("📲 WhatsApp", wa_url, type="primary", use_container_width=True)
        s2.link_button("𝕏 Post on X / Twitter", x_url, use_container_width=True)
        s3, s4 = st.columns(2)
        s3.link_button("📘 Share on Facebook", fb_url, use_container_width=True)
        s4.link_button("✈️ Share on Telegram", tg_url, use_container_width=True)

def get_countdown_badge(lock_iso, status):
    if status == "FINISHED":
        return "<span class='badge-pill' style='background:#1e3a8a; color:#93c5fd;'>🏁 Official Result In</span>"
    try:
        dt = datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
        secs = int((dt - datetime.now(timezone.utc)).total_seconds())
        if secs <= 0 or status != "OPEN":
            return "<span class='badge-pill' style='background:#7f1d1d; color:#fca5a5;'>🔒 Locked • In Ring</span>"
        mins = secs // 60
        hrs, rem_m = divmod(mins, 60)
        days, rem_h = divmod(hrs, 24)
        if days > 0:
            txt, bg, fg = f"🟢 Locks in {days}d {rem_h}h", "#14532d", "#86efac"
        elif hrs > 0:
            txt, bg, fg = f"🟢 Locks in {hrs}h {rem_m}m", "#14532d", "#86efac"
        else:
            txt, bg, fg = f"🟠 Closing Soon: {rem_m}m left!", "#78350f", "#fde68a"
        return f"<span class='badge-pill' style='background:{bg}; color:{fg};'>{txt}</span>"
    except Exception:
        return ""
def render_crowd_sentiment(fight, all_picks):
    f_picks = [p for p in all_picks if p["fight_id"] == fight["id"]]
    total = len(f_picks)
    if total == 0:
        st.caption("📊 **Crowd Sentiment:** Be the first to lock in a pick on this bout!")
        return {"a_pct": 50, "b_pct": 50, "d_pct": 0, "ko_pct": 50, "dec_pct": 50, "total": 0}
    cnt_a = sum(1 for p in f_picks if p["pick_winner"] == fight["fighter_a"])
    cnt_b = sum(1 for p in f_picks if p["pick_winner"] == fight["fighter_b"])
    cnt_d = sum(1 for p in f_picks if p["pick_winner"] == "Draw")
    pct_a, pct_b = round((cnt_a / total) * 100), round((cnt_b / total) * 100)
    pct_d = max(0, 100 - pct_a - pct_b) if cnt_d > 0 else 0
    if pct_d == 0 and (pct_a + pct_b) != 100:
        pct_b = 100 - pct_a
    ko_cnt = sum(1 for p in f_picks if p.get("pick_method") == "KO/TKO")
    dec_cnt = sum(1 for p in f_picks if p.get("pick_method") == "Decision")
    m_tot = max(1, ko_cnt + dec_cnt)
    ko_pct, dec_pct = round((ko_cnt / m_tot) * 100), round((dec_cnt / m_tot) * 100)
    draw_lbl = f" • 🤝 {pct_d}% Draw" if pct_d > 0 else ""
    st.markdown(
        f"<small>📊 <strong>Crowd Picks ({total} picks):</strong> 🟥 {pct_a}% {fight['fighter_a']} &nbsp;|&nbsp; 🟦 {pct_b}% {fight['fighter_b']}{draw_lbl}</small>"
        f"<div class='crowd-bar'><div style='width:{pct_a}%; background:#ef4444;'></div><div style='width:{pct_d}%; background:#94a3b8;'></div><div style='width:{pct_b}%; background:#3b82f6;'></div></div>",
        unsafe_allow_html=True
    )
    return {"a_pct": pct_a, "b_pct": pct_b, "d_pct": pct_d, "ko_pct": ko_pct, "dec_pct": dec_pct, "total": total}
UK_STD_FRACTIONS = [
    (1, 20), (1, 16), (1, 14), (1, 12), (1, 10), (1, 9), (1, 8), (1, 7), (1, 6), (1, 5),
    (2, 9), (1, 4), (2, 7), (3, 10), (1, 3), (4, 11), (2, 5), (4, 9), (1, 2), (8, 15),
    (4, 7), (8, 13), (4, 6), (8, 11), (4, 5), (5, 6), (10, 11), (1, 1), (11, 10), (6, 5),
    (5, 4), (11, 8), (6, 4), (13, 8), (7, 4), (15, 8), (2, 1), (9, 4), (5, 2), (11, 4),
    (3, 1), (10, 3), (7, 2), (4, 1), (9, 2), (5, 1), (11, 2), (6, 1), (13, 2), (7, 1),
    (15, 2), (8, 1), (17, 2), (9, 1), (10, 1), (11, 1), (12, 1), (14, 1), (16, 1), (18, 1),
    (20, 1), (22, 1), (25, 1), (28, 1), (33, 1), (40, 1), (50, 1), (66, 1), (80, 1), (100, 1)
]

def format_uk_dual_odds(odds_str):
    clean = (odds_str or "").replace("Odds TBC", "").strip()
    if not clean:
        return "—"
    try:
        dec_val = float(clean.split()[0])
        if dec_val <= 1.01:
            return clean
        pct_part = f" ({clean.split('(')[1]}" if "(" in clean else ""
        target = dec_val - 1.0
        num, den = min(UK_STD_FRACTIONS, key=lambda pair: abs((pair[0] / pair[1]) - target))
        frac_txt = "Evs" if (num == 1 and den == 1) else f"{num}/{den}"
        return f"{frac_txt} • {dec_val:.2f}{pct_part}"
    except Exception:
        return clean

def get_watch_info(event_name, fighter_a="", fighter_b=""):
    ev = (event_name or "").lower()
    if "dazn" in ev:
        return "Live on DAZN UK", DAZN_AFFILIATE_URL
    if "sky" in ev or "now" in ev:
        return "Live on Sky Sports / NOW", NOW_SPORTS_URL
    if "tnt" in ev or "discovery" in ev:
        return "Live on TNT Sports / discovery+", TNT_SPORTS_URL
    if "prime" in ev or "amazon" in ev:
        return "Live on Amazon Prime Video UK", PRIME_VIDEO_URL
    if "netflix" in ev:
        return "Live on Netflix", ""
    fallback_url = DAZN_AFFILIATE_URL or PRIME_VIDEO_URL or NOW_SPORTS_URL or TNT_SPORTS_URL
    if fallback_url:
        return "Check Live UK TV & Streaming", fallback_url
    return "", ""
def calculate_fight_points(pick, fight):
    if fight["status"] != "FINISHED" or not fight.get("actual_winner"):
        return 0, False
    w_pick, m_pick, r_pick = pick["pick_winner"], pick.get("pick_method", "Winner Only"), pick.get("pick_round")
    w_act, m_act, r_act = fight["actual_winner"], fight.get("actual_method", "Official Result"), fight.get("actual_round")
    if w_pick == "Draw" and w_act == "Draw":
        return 15, True
    if w_pick != w_act:
        return 0, False
    pts, perfect = 5, False
    if m_act in ["KO/TKO", "Decision"] and m_pick == m_act:
        pts += 3
        if m_act == "KO/TKO" and r_pick == r_act:
            pts, perfect = pts + 5, True
        elif m_act == "Decision":
            perfect = True
    return pts, perfect

def is_locked(lock_iso):
    try:
        return datetime.now(timezone.utc) >= datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
    except Exception:
        return False

def format_fight_times(lock_iso):
    try:
        dt_utc = datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
        uk_str = dt_utc.astimezone(ZoneInfo("Europe/London")).strftime("%a %d %b, %H:%M UK")
        et_str = dt_utc.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M ET")
        pt_str = dt_utc.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%H:%M PT")
        return f"🕒 {uk_str} | {et_str} | {pt_str}"
    except Exception:
        return lock_iso.replace("T", " ")[:16] + " UTC"

def is_within_last_7_days(lock_iso):
    try:
        return datetime.fromisoformat(lock_iso.replace("Z", "+00:00")) >= (datetime.now(timezone.utc) - timedelta(days=7))
    except Exception:
        return True

def is_clean_name(text):
    clean_check = text.replace(" ", "").replace("_", "").replace("-", "")
    return 3 <= len(text) <= 20 and clean_check.isalnum() and not profanity.contains_profanity(text)

def is_clean_text(text, max_len=40):
    return 2 <= len(text) <= max_len and not profanity.contains_profanity(text)
def get_league_roster(league_name, all_leagues, all_picks):
    lg_key = league_name.strip().upper()
    info = all_leagues.get(lg_key, {})
    names = {}
    if info.get("creator_username"):
        names[info["creator_username"].lower()] = info["creator_username"]
    for raw_m in (info.get("members") or "").split(","):
        m_clean = raw_m.strip()
        if m_clean:
            names[m_clean.lower()] = m_clean
    for p in all_picks:
        if (p.get("league_code") or "").upper() == lg_key:
            names[p["username"].lower()] = p["username"]
    return sorted(names.values(), key=lambda x: x.lower())

def record_league_member(league_name, username, all_leagues):
    if not supabase or not league_name or league_name == "GLOBAL":
        return
    lg_key = league_name.strip().upper()
    info = all_leagues.get(lg_key, {})
    existing = [x.strip() for x in (info.get("members") or "").split(",") if x.strip()]
    if username.lower() not in [x.lower() for x in existing]:
        existing.append(username)
        try:
            supabase.table("leagues").update({"members": ",".join(existing)}).eq("league_name", lg_key).execute()
        except Exception:
            pass

def get_user_local_leagues(username, all_picks, all_leagues):
    u_low = username.strip().lower()
    created = [lg for lg, info in all_leagues.items() if (info.get("creator_username") or "").lower() == u_low]
    member_of = [lg for lg, info in all_leagues.items() if u_low in [x.strip().lower() for x in (info.get("members") or "").split(",") if x.strip()]]
    joined = [p.get("league_code", "").upper() for p in all_picks if p["username"].lower() == u_low and (p.get("league_code") or "GLOBAL").upper() != "GLOBAL"]
    return sorted(list(set(created + member_of + joined)))

def build_share_slip_text(player, league, picks_list, fight_lookup, invite_code=""):
    header = f"🥊 {player}'s Fight Night Picks" + (f" ({league})" if league != "GLOBAL" else "")
    lines = [header, ""]
    for p in picks_list:
        f = fight_lookup.get(p["fight_id"], {})
        bout = f"{f.get('fighter_a', 'Fighter A')} vs {f.get('fighter_b', 'Fighter B')}"
        m_txt = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
        rd_txt = f" Rd {p['pick_round']}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
        lines.append(f"• {bout}: {p['pick_winner']}{m_txt}{rd_txt}")
    link = build_local_invite_link(league, invite_code) if (league != "GLOBAL" and invite_code) else APP_SHARE_URL
    lines.extend(["", f"Join & Play 100% Free 👉 {link}"])
    return "\n".join(lines)
def render_affiliate_banner():
    if AFFILIATE_URL and AFFILIATE_TEXT:
        title = AFFILIATE_TITLE or "🔥 Fight Night Free Bet Offer (18+)"
        st.markdown(f"<div class='promo-box'><strong>{title}</strong><br/><span>{AFFILIATE_TEXT} — <a href='{AFFILIATE_URL}' target='_blank' rel='noopener noreferrer'>Claim Offer &rarr;</a></span><br/><small style='color:#9ca3af;'>18+ | T&Cs Apply | GambleAware.org</small></div>", unsafe_allow_html=True)

def render_amazon_banner():
    if AMAZON_URL and AMAZON_TEXT:
        title = AMAZON_TITLE or "🥊 Fight Night & Gym Gear Picks"
        st.markdown(f"<div class='promo-box'><strong>{title}</strong><br/><span>{AMAZON_TEXT} — <a href='{AMAZON_URL}' target='_blank' rel='noopener noreferrer'>Shop on Amazon UK &rarr;</a></span><br/><small style='color:#9ca3af;'>As an Amazon Associate I earn from qualifying purchases.</small></div>", unsafe_allow_html=True)

def get_fights():
    return (supabase.table("fights").select("*").order("lock_time", desc=False).execute().data or []) if supabase else []

def get_all_picks():
    return (supabase.table("picks").select("*").execute().data or []) if supabase else []

def get_leagues():
    if not supabase:
        return {}
    res = supabase.table("leagues").select("*").execute()
    return {row["league_name"].upper(): row for row in (res.data or [])}
@st.dialog("🥊 Fight Card Picks Locked In!")
def show_confirmation_modal(player, league, picks_list, fight_lookup, invite_code=""):
    label = "Main Pro Predictor" if league == "GLOBAL" else f"Local Predictor: {league}"
    st.success(f"Your predictions are saved for **{player}** ({label})!")
    st.write("Here is your official Fight Night slip:")
    for p in picks_list:
        method_txt = f"({p['pick_method']})" if p["pick_method"] != "Draw" else ""
        round_txt = f"Rd {p['pick_round']}" if p["pick_method"] == "KO/TKO" and p["pick_round"] else ""
        st.markdown(f"🥊 **{p['pick_winner']}** {method_txt} {round_txt}")
    st.info("🔔 **Undercard Alert:** Extra bouts are sometimes added to fight cards closer to fight night — check back before ringwalk so you don't miss out on points!")
    slip_txt = build_share_slip_text(player, league, picks_list, fight_lookup, invite_code)
    slip_link = build_local_invite_link(league, invite_code) if (league != "GLOBAL" and invite_code) else APP_SHARE_URL
    mx_url, mfb_url, _ = build_social_urls(slip_txt, slip_link)
    ms1, ms2, ms3 = st.columns(3)
    ms1.link_button("📲 WhatsApp", build_whatsapp_url(slip_txt), use_container_width=True)
    ms2.link_button("𝕏 Post", mx_url, use_container_width=True)
    ms3.link_button("📘 Facebook", mfb_url, use_container_width=True)
    if TIP_JAR_URL:
        st.link_button("🩹 Tip the Cutman (Keep It 100% Free)", TIP_JAR_URL, use_container_width=True)
    render_affiliate_banner()
    render_amazon_banner()
    st.caption("Click 'Edit My Picks' anytime before ringwalk if you change your mind.")
    if st.button("View My Locked-In Slip", type="primary", use_container_width=True, key="modal_close_btn"):
        st.rerun()

st.title("🥊 Free Boxing Fight Night Predictor")
st.write("**5 pts** Correct Winner • **+3 pts** Exact Method (KO/TKO or Decision) • **+5 pts** Exact KO Round • **15 pts** Draw!")
if not supabase:
    st.error("⚠️ Database not connected. Check 'SUPABASE_URL' and 'SUPABASE_KEY' in Streamlit Secrets.")
all_fights, all_picks, all_leagues = get_fights(), get_all_picks(), get_leagues()
fight_lookup = {f["id"]: f for f in all_fights}
is_admin_view = st.query_params.get("admin") == "true"
qp_league = str(st.query_params.get("league", "")).strip().upper()
qp_code = str(st.query_params.get("code", "")).strip().upper()
invited_league_obj = all_leagues[qp_league] if (qp_league and qp_league != "GLOBAL" and qp_league in all_leagues and qp_code == all_leagues[qp_league]["invite_code"].upper()) else None
nav_options = ["🥊 Make Fight Picks", "📋 My Current Picks", "🏆 Leaderboard"] + (["🔐 Promoter Admin"] if is_admin_view else [])
if "next_page" in st.session_state:
    st.session_state["current_page"] = st.session_state.pop("next_page")
if "current_page" not in st.session_state or st.session_state["current_page"] not in nav_options:
    st.session_state["current_page"] = "🥊 Make Fight Picks"
selected_page = st.radio("Navigation", nav_options, key="current_page", horizontal=True, label_visibility="collapsed")
st.divider()
if selected_page == "🥊 Make Fight Picks":
    if not st.session_state.get("profile_confirmed"):
        if invited_league_obj and not st.session_state.get("bypass_invite_landing"):
            host_name = invited_league_obj.get("creator_username", "the Host")
            inv_prize = invited_league_obj.get("prize_note", "")
            prize_sub = f"<p style='margin:6px 0 0 0; color:#fbbf24;'>🏆 <strong>Group Prize:</strong> {inv_prize} <em>(Handled offline by host)</em></p>" if inv_prize else ""
            hero_html = f"<div class='invite-hero'><h3 style='margin:0 0 6px 0; color:#4ade80;'>🎟️ You've Been Invited to: {qp_league}</h3><p style='margin:0; color:#e2e8f0;'>Hosted by <strong>{host_name}</strong> • Private VIP Access Unlocked</p>{prize_sub}</div>"
            st.markdown(hero_html, unsafe_allow_html=True)
            st.subheader("Create Your Player Account to Unlock the Fight Card")
            with st.form("direct_invite_signup_form"):
                d_col1, d_col2, d_col3 = st.columns([1.6, 1.4, 1.5])
                in_user = d_col1.text_input("Choose Your Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
                in_pw = d_col2.text_input("Create Personal Password (6+ chars)", value=st.session_state.get("active_pw", ""), type="password", placeholder="Protects your picks").strip()
                in_rec = d_col3.text_input("Recovery Word (Optional)", value=st.session_state.get("active_rec", ""), placeholder="e.g. favourite boxer").strip()
                direct_submitted = st.form_submit_button(f"🥊 Enter {qp_league} & Make My Picks", type="primary", use_container_width=True)
            if direct_submitted:
                existing_rows = [p for p in all_picks if p["username"].lower() == in_user.lower()]
                saved_pw = existing_rows[0].get("pin") if existing_rows else None
                canonical_user = existing_rows[0]["username"] if existing_rows else in_user
                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif saved_pw and not check_pw(in_pw, saved_pw):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter your matching **Personal Password** to sign in, or pick a different nickname.")
                else:
                    if existing_rows and in_rec and supabase:
                        supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                    record_league_member(qp_league, canonical_user, all_leagues)
                    if not existing_rows:
                        send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} ({qp_league})", f"New player '{canonical_user}' joined via VIP invite to '{qp_league}'.\nTotal active players: {len({p['username'] for p in all_picks}) + 1}")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"] = canonical_user, in_pw, in_rec
                    st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = qp_league, invited_league_obj["invite_code"], True
                    st.rerun()
            if st.button("← Switch to Main Pro Predictor or Create Your Own League", key="bypass_invite_btn"):
                st.session_state["bypass_invite_landing"] = True
                st.rerun()
        else:
            st.subheader("Step 1: Choose Which Predictor You Want to Play")
            mode_options = [
                "🌍 Main Pro Fight Predictor (Open to Everyone)",
                "🏠 Join a Local Predictor (Have a Name & Password)",
                "➕ Create Your Own Local Predictor (Pick Pro Fights or Make Your Own Card)"
            ]
            default_mode_idx = 1 if (qp_league and qp_league != "GLOBAL") else 0
            if qp_league and qp_league != "GLOBAL" and not invited_league_obj:
                st.warning(f"⚠️ The invite link for **{qp_league}** was invalid or expired. Double-check the name and `BOX-...` code below.")
            mode = st.radio("Select Mode:", mode_options, index=default_mode_idx)
            with st.form("confirm_player_form"):
                st.markdown("#### Your Player Details")
                p_col1, p_col2, p_col3 = st.columns([1.6, 1.4, 1.5])
                in_user = p_col1.text_input("Your Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
                in_pw = p_col2.text_input("Personal Password (6+ chars)", value=st.session_state.get("active_pw", ""), type="password", placeholder="Protects your nickname").strip()
                in_rec = p_col3.text_input("Recovery Word (Optional)", value=st.session_state.get("active_rec", ""), placeholder="e.g. favourite boxer / pet").strip()
                in_league, in_invite, in_prize = "GLOBAL", "", ""
                if mode.startswith("🏠"):
                    st.markdown("#### Local Predictor Details")
                    l_col1, l_col2 = st.columns(2)
                    in_league = l_col1.text_input("Local Predictor Name", value=qp_league if qp_league != "GLOBAL" else "", placeholder="e.g. ESSEXBOXING").strip().upper()
                    in_invite = l_col2.text_input("Unique Invite Password (Given by Creator)", value=qp_code, placeholder="e.g. BOX-A1B2C3").strip().upper()
                elif mode.startswith("➕"):
                    st.markdown("#### Name Your New Local Predictor")
                    c_col1, c_col2 = st.columns(2)
                    in_league = c_col1.text_input("Unique Local Predictor Name", placeholder="e.g. REDLIONPUB or YORKHALL").strip().upper()
                    in_prize = c_col2.text_input("🏆 Offline Prize / Bragging Rights (Optional)", placeholder="e.g. £20 Bar Tab • Handled offline by host").strip()
                    st.caption("💡 Next, you'll get a QR Card (.png) + Printable A4 Poster (.pdf) + Social & WhatsApp Links!")
                submitted = st.form_submit_button("✅ Confirm & Continue", type="primary", use_container_width=True)
            if submitted:
                existing_rows = [p for p in all_picks if p["username"].lower() == in_user.lower()]
                saved_pw = existing_rows[0].get("pin") if existing_rows else None
                canonical_user = existing_rows[0]["username"] if existing_rows else in_user
                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif saved_pw and not check_pw(in_pw, saved_pw):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter the matching **Personal Password** to unlock it (or use **Forgot Nickname / Password?** below).")
                elif mode.startswith("🏠"):
                    league_info = all_leagues.get(in_league)
                    if not in_league or not league_info:
                        st.error(f"⚠️ Local Predictor **{in_league}** was not found. Check the spelling with the person who created it!")
                    elif in_invite != league_info["invite_code"].upper():
                        st.error(f"🔒 Incorrect Invite Password for **{in_league}**! Ask the creator for the exact 'BOX-...' code.")
                    else:
                        if existing_rows and in_rec and supabase:
                            supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                        record_league_member(in_league, canonical_user, all_leagues)
                        if not existing_rows:
                            send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} ({in_league})", f"New player '{canonical_user}' joined Local Predictor '{in_league}'.\nTotal active players: {len({p['username'] for p in all_picks}) + 1}")
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"] = canonical_user, in_pw, in_rec
                        st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = in_league, league_info["invite_code"], True
                        st.rerun()
                elif mode.startswith("➕"):
                    if not is_clean_name(in_league) or in_league == "GLOBAL":
                        st.error("⚠️ Local Predictor Name must be 3–20 clean characters (and cannot be 'GLOBAL').")
                    elif in_league in all_leagues:
                        st.error(f"⚠️ The name **{in_league}** is already taken! Choose another name, or select **Join a Local Predictor** above.")
                    elif supabase:
                        new_code = generate_invite_code()
                        clean_prize = in_prize[:80] if (in_prize and is_clean_text(in_prize, max_len=80)) else ""
                        supabase.table("leagues").insert({"league_name": in_league, "invite_code": new_code, "creator_username": canonical_user, "selected_fights": "", "prize_note": clean_prize, "members": canonical_user}).execute()
                        if existing_rows and in_rec:
                            supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                        send_admin_alert_email(f"🏠 New Local League Created: {in_league} by {canonical_user}", f"Host '{canonical_user}' created Local Predictor '{in_league}' (Invite Code: {new_code}).\nPrize note: {clean_prize or 'None'}")
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"] = canonical_user, in_pw, in_rec
                        st.session_state["active_league"], st.session_state["active_invite"], st.session_state["just_created_league"] = in_league, new_code, True
                        st.session_state["profile_confirmed"], st.session_state["next_page"] = True, "📋 My Current Picks"
                        st.rerun()
                else:
                    if existing_rows and in_rec and supabase:
                        supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                    if not existing_rows:
                        send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} (Main Pro Predictor)", f"New player '{canonical_user}' signed up to Main Pro Fight Predictor.\nTotal active players: {len({p['username'] for p in all_picks}) + 1}")
                    user_lgs = get_user_local_leagues(canonical_user, all_picks, all_leagues)
                    auto_lg = user_lgs[-1] if user_lgs else "GLOBAL"
                    auto_inv = all_leagues.get(auto_lg, {}).get("invite_code", "") if auto_lg != "GLOBAL" else ""
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"] = canonical_user, in_pw, in_rec
                    st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = auto_lg, auto_inv, True
                    st.rerun()
            with st.expander("🔑 Forgot Nickname or Password?", expanded=False):
                tab_find, tab_reset = st.tabs(["🔍 Find My Nickname", "🔄 Reset My Password"])
                with tab_find:
                    search_q = st.text_input("Type part of your nickname (min 2 letters):", key="find_user_q").strip()
                    if len(search_q) >= 2:
                        matches = [n for n in sorted({p["username"] for p in all_picks}) if search_q.lower() in n.lower()]
                        if matches:
                            st.success("Matching player nicknames found: " + ", ".join(f"**{m}**" for m in matches[:15]))
                        else:
                            st.info("No matching nicknames found yet.")
                with tab_reset:
                    st.caption("Enter your exact nickname and the **Personal Recovery Word** you set when signing up.")
                    with st.form("self_reset_pw_form"):
                        r_col1, r_col2 = st.columns(2)
                        rst_user = r_col1.text_input("Your Exact Nickname").strip()
                        rst_proof = r_col2.text_input("Your Personal Recovery Word", type="password").strip()
                        r_col3, r_col4 = st.columns(2)
                        rst_new_pw = r_col3.text_input("New Personal Password (6+ chars)", type="password").strip()
                        rst_new_rec = r_col4.text_input("New Recovery Word (Optional)", placeholder="Leave blank to keep current").strip()
                        rst_btn = st.form_submit_button("Reset Password Now", type="primary")
                    if rst_btn:
                        user_rows = [p for p in all_picks if p["username"].lower() == rst_user.lower()]
                        if not rst_user or not user_rows:
                            st.error("⚠️ Nickname not found. Check spelling in the 'Find My Nickname' tab.")
                        elif len(rst_new_pw) < 6:
                            st.error("⚠️ New Personal Password must be at least **6 characters** long.")
                        else:
                            exact_name, stored_pin = user_rows[0]["username"], user_rows[0].get("pin", "")
                            if not has_recovery_set(stored_pin):
                                st.error("🔒 No Recovery Word was set on this account. Email **freeboxingfightnightpredictor@gmail.com** with your nickname to request a password reset, then set a Recovery Word inside **My Current Picks**.")
                            elif not check_recovery_word(rst_proof, stored_pin):
                                st.error("🔒 Incorrect Personal Recovery Word for this nickname.")
                            elif supabase:
                                updated_pin = pack_pin_and_recovery(rst_new_pw, rst_new_rec) if rst_new_rec else (f"{hash_pw(rst_new_pw)}|{unpack_pin_and_recovery(stored_pin)[1]}" if unpack_pin_and_recovery(stored_pin)[1] else hash_pw(rst_new_pw))
                                supabase.table("picks").update({"pin": updated_pin}).eq("username", exact_name).execute()
                                st.success(f"✅ Password updated for **{exact_name}**! You can now log in above with your new password.")
    else:
        username = st.session_state["active_user"]
        user_pw_packed = pack_pin_and_recovery(st.session_state["active_pw"], st.session_state.get("active_rec", ""))
        existing_user_rows = [p for p in all_picks if p["username"].lower() == username.lower()]
        if existing_user_rows and not st.session_state.get("active_rec"):
            _, existing_rec_hash = unpack_pin_and_recovery(existing_user_rows[0].get("pin", ""))
            if existing_rec_hash:
                user_pw_packed = f"{hash_pw(st.session_state['active_pw'])}|{existing_rec_hash}"
        user_lgs = get_user_local_leagues(username, all_picks, all_leagues)
        league_code = st.session_state.get("active_league", "GLOBAL")
        if user_lgs:
            switcher_opts = ["GLOBAL"] + user_lgs
            if league_code not in switcher_opts:
                switcher_opts.append(league_code)
            picked_view = st.selectbox("🎯 Switch Active Predictor (Your Saved Leagues):", switcher_opts, index=switcher_opts.index(league_code), key="picks_top_lg_switcher")
            if picked_view != league_code:
                league_code = picked_view
                st.session_state["active_league"] = league_code
                st.session_state["active_invite"] = all_leagues.get(league_code, {}).get("invite_code", "") if league_code != "GLOBAL" else ""
                st.rerun()
        invite_code = all_leagues.get(league_code, {}).get("invite_code", "") if league_code != "GLOBAL" else ""
        league_info = all_leagues.get(league_code, {})
        bar_l, bar_r = st.columns([3.5, 1])
        if league_code == "GLOBAL":
            bar_l.info(f"🌍 Playing: **Main Pro Fight Predictor** | Player: **{username}**")
        else:
            roster = get_league_roster(league_code, all_leagues, all_picks)
            bar_l.success(f"🏠 Playing Local Predictor: **{league_code}** ({len(roster)} players joined) | Player: **{username}**")
        if bar_r.button("🔄 Switch Player / Join New", use_container_width=True, key="switch_pred_btn"):
            st.session_state["profile_confirmed"] = False
            st.rerun()
        if league_code != "GLOBAL":
            if league_info.get("prize_note"):
                st.info(f"🏆 **Group Prize / Bragging Rights:** {league_info['prize_note']}  \n*(Handled offline by host • This site handles no money)*")
            roster = get_league_roster(league_code, all_leagues, all_picks)
            picked_users = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").upper() == league_code}
            with st.expander(f"👥 League Roster — Who's In {league_code} ({len(roster)} Players)", expanded=False):
                roster_badges = [f"**{m}** {'✅' if m.lower() in picked_users else '⏳'}" for m in roster]
                st.markdown(" &nbsp;•&nbsp; ".join(roster_badges))
                st.caption("✅ = Picks Locked In  |  ⏳ = Joined (Picks Pending)")
        if league_code != "GLOBAL" and invite_code:
            with st.expander(f"📲 Invite Friends to {league_code} (QR Card, A4 Poster, WhatsApp & Social)", expanded=False):
                render_local_invite_kit(league_code, invite_code, key_suffix="picks_page", prize_note=league_info.get("prize_note", ""))
        if league_code == "GLOBAL":
            pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
            open_pro = [f for f in pro_fights if f["status"] == "OPEN" and not is_locked(f["lock_time"])]
            recent_finished = [f for f in pro_fights if f["status"] == "FINISHED" and is_within_last_7_days(f["lock_time"])]
            all_available_fights = recent_finished + open_pro
        else:
            chosen_pro_ids = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
            all_available_fights = [f for f in all_fights if (f.get("league_scope") or "").upper() == league_code or f["id"] in chosen_pro_ids]
        if not all_available_fights:
            if league_code != "GLOBAL":
                st.info(f"No fights added to **{league_code}** yet! Use **Build Your Fight Card** to select Pro Fights or add your own custom bouts.")
                if st.button("➕ Build My Fight Card Now", type="primary", key="build_card_redirect_btn"):
                    st.session_state["next_page"] = "📋 My Current Picks"
                    st.rerun()
            else:
                st.info("No fights on the current card — the next fight card automatically unlocks here as soon as bouts are scheduled!")
        else:
            user_picks = {p["fight_id"]: p for p in existing_user_rows}
            uk_tz = ZoneInfo("Europe/London")
            date_groups = {}
            for item in all_available_fights:
                try:
                    dt_uk = datetime.fromisoformat(item["lock_time"].replace("Z", "+00:00")).astimezone(uk_tz)
                    d_key, d_lbl = dt_uk.strftime("%Y-%m-%d"), dt_uk.strftime("%a %d %b %Y")
                except Exception:
                    d_key = (item.get("lock_time") or "TBC")[:10]
                    d_lbl = d_key
                date_groups.setdefault(d_key, {"label": d_lbl, "fights": []})["fights"].append(item)
            sorted_d_keys = sorted(date_groups.keys())
            today_uk_str = datetime.now(uk_tz).strftime("%Y-%m-%d")
            upcoming_keys = [k for k in sorted_d_keys if k >= today_uk_str]
            default_d_key = upcoming_keys[0] if upcoming_keys else sorted_d_keys[-1]
            date_options, key_by_option = [], {}
            for dk in sorted_d_keys:
                grp = date_groups[dk]
                unpicked_cnt = sum(1 for x in grp["fights"] if x["status"] == "OPEN" and not is_locked(x["lock_time"]) and x["id"] not in user_picks)
                tag = f" • 🆕 {unpicked_cnt} unpicked" if unpicked_cnt > 0 else " • ✅ All picked"
                opt_str = f"📅 {grp['label']} ({len(grp['fights'])} bouts{tag})"
                date_options.append(opt_str)
                key_by_option[opt_str] = dk
            all_dates_opt = f"🗓️ Show All Dates ({len(all_available_fights)} total bouts)"
            date_options.append(all_dates_opt)
            key_by_option[all_dates_opt] = "ALL"
            default_opt_idx = next((i for i, opt in enumerate(date_options) if key_by_option[opt] == default_d_key), 0)
            chosen_date_opt = st.selectbox("📅 Choose Fight Night Day & Date:", date_options, index=default_opt_idx, key=f"date_filter_{league_code}")
            visible_fights = all_available_fights if key_by_option[chosen_date_opt] == "ALL" else date_groups[key_by_option[chosen_date_opt]]["fights"]

            rows_to_save = []
            h_col1, h_col2 = st.columns([3, 1.3])
            h_col1.subheader("Step 2: Pick Your Winners")
            if h_col2.button("🎲 Randomise Open Picks", use_container_width=True, key="rnd_all_btn"):
                for vf in visible_fights:
                    if vf["status"] == "OPEN" and not is_locked(vf["lock_time"]):
                        st.session_state[f"w_{vf['id']}"] = random.choice([vf["fighter_a"], vf["fighter_b"]])
                        st.session_state[f"m_{vf['id']}"] = random.choice(["KO/TKO", "Decision"])
                        st.session_state[f"r_{vf['id']}"] = random.randint(1, 12)
                st.rerun()
            UNPICKED_LABEL = "— Select Winner (Unpicked) —"
            for f in visible_fights:
                locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
                existing = user_picks.get(f["id"], {})
                is_unpicked = (not locked) and (not existing)
                with st.container(border=True):
                    top_b1, top_b2 = st.columns([3, 1.3])
                    top_b1.caption(f"🏟️ {f['event_name']} • Ringwalk: **{format_fight_times(f['lock_time'])}**")
                    unpicked_pill = "<span class='badge-pill' style='background:#78350f; color:#fde68a; border:1px solid #f59e0b; margin-right:6px;'>🆕 UNPICKED</span>" if is_unpicked else ""
                    top_b2.markdown(f"<div style='text-align:right;'>{unpicked_pill}{get_countdown_badge(f['lock_time'], f['status'])}</div>", unsafe_allow_html=True)
                    st.markdown(
                        f"<div style='margin: 4px 0 6px 0; font-size: 21px; font-weight: 800; line-height: 1.4;'>"
                        f"<span style='background:#7f1d1d; color:#fca5a5; border:1px solid #ef4444; padding:2px 7px; border-radius:4px; font-size:11px; vertical-align:middle; letter-spacing:0.6px;'>RED</span> {f['fighter_a']} "
                        f"<span style='color:#9ca3af; font-size:15px; font-weight:600; margin:0 6px;'>VS</span> "
                        f"<span style='background:#1e3a8a; color:#93c5fd; border:1px solid #3b82f6; padding:2px 7px; border-radius:4px; font-size:11px; vertical-align:middle; letter-spacing:0.6px;'>BLUE</span> {f['fighter_b']}"
                        f"</div>",
                        unsafe_allow_html=True
                    )
                    w_cls, t_inf = (f.get("weight_class") or "").strip(), (f.get("title_info") or "").strip()
                    if w_cls or t_inf:
                        w_badge = f"<span class='badge-pill' style='background:#1e293b; color:#e2e8f0; border:1px solid #475569; margin-right:6px;'>⚖️ {w_cls}</span>" if w_cls else ""
                        t_badge = f"<span class='badge-pill' style='background:#451a03; color:#fbbf24; border:1px solid #d97706;'>🏆 {t_inf}</span>" if t_inf else ""
                        st.markdown(f"<div style='margin-bottom:6px;'>{w_badge}{t_badge}</div>", unsafe_allow_html=True)
                    broadcaster, watch_url = get_watch_info(f.get("event_name"), f.get("fighter_a"), f.get("fighter_b"))
                    if broadcaster and f["status"] == "OPEN":
                        if watch_url:
                            st.markdown(f"<div class='watch-bar'>📺 <strong>Where to Watch:</strong> <strong>{broadcaster}</strong> — <a href='{watch_url}' target='_blank' rel='noopener noreferrer'>Stream / Sign Up Here &rarr;</a> <small style='color:#94a3b8;'>(Affiliate Link • 18+)</small></div>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<div class='watch-bar'>📺 <strong>Where to Watch:</strong> <strong>{broadcaster}</strong></div>", unsafe_allow_html=True)

                    crowd_stats = render_crowd_sentiment(f, all_picks)
                    with st.expander("📊 Tale of the Tape, Bookie Odds & Bout History", expanded=False):
                        rec_a = (f.get("record_a") or "").replace("Record TBC", "").strip()
                        rec_b = (f.get("record_b") or "").replace("Record TBC", "").strip()
                        odd_a = format_uk_dual_odds(f.get("odds_a"))
                        odd_b = format_uk_dual_odds(f.get("odds_b"))
                        t1, t2, t3 = st.columns(3)
                        t1.metric(f"🟥 {f['fighter_a']}", odd_a, f"Record: {rec_a}" if rec_a else f"Crowd Backing: {crowd_stats['a_pct']}%")
                        t2.metric(f"🟦 {f['fighter_b']}", odd_b, f"Record: {rec_b}" if rec_b else f"Crowd Backing: {crowd_stats['b_pct']}%")
                        t3.metric("💥 Crowd Method Split", f"{crowd_stats['ko_pct']}% KO / {crowd_stats['dec_pct']}% Dec", f"{crowd_stats['total']} total picks")
                        q_fa, q_fb = urllib.parse.quote(f"{f['fighter_a']} boxrec"), urllib.parse.quote(f"{f['fighter_b']} boxrec")
                        g_host = "https://" + ".".join(["www", "google", "com"])
                        st.markdown(f"🔎 **Full Bout History:** [🟥 {f['fighter_a']} (BoxRec)]({g_host}/search?q={q_fa}) &nbsp;•&nbsp; [🟦 {f['fighter_b']} (BoxRec)]({g_host}/search?q={q_fb})")
                        st.caption("💡 Tip: Picking an underdog (<25% crowd backing) who wins earns you the **💎 Underdog Hunter** badge on the Leaderboard!")
                    if locked:
                        pts = 0
                        if existing:
                            pts, _ = calculate_fight_points(existing, f)
                            m_txt = f" via {existing['pick_method']}" if existing.get("pick_method") not in [None, "Winner", "Winner Only"] else ""
                            rd_txt = f" (Rd {existing['pick_round']})" if existing.get("pick_method") == "KO/TKO" and existing.get("pick_round") else ""
                            st.write(f"Your Pick: **{existing['pick_winner']}{m_txt}{rd_txt}**")
                        else:
                            st.write("No pick submitted before ringwalk.")
                        if f["status"] == "FINISHED":
                            act_m = f.get("actual_method", "Official Result")
                            m_res = f"by {act_m}" if act_m in ["KO/TKO", "Decision"] else ""
                            r_res = f"Rd {f['actual_round']}" if act_m == "KO/TKO" and f.get("actual_round") else ""
                            st.success(f"Official Result: **{f['actual_winner']} {m_res} {r_res}** | You scored **+{pts} pts**")
                        else:
                            st.warning("🔒 Ringwalk reached — picks locked!")

                    else:
                        col_w, col_m, col_r = st.columns([2.2, 1.8, 1])
                        winner_opts = [UNPICKED_LABEL, f["fighter_a"], f["fighter_b"], "Draw"]
                        def_w = winner_opts.index(existing["pick_winner"]) if existing.get("pick_winner") in winner_opts else 0
                        pick_w = col_w.selectbox("Who Wins?", winner_opts, index=def_w, key=f"w_{f['id']}")
                        if pick_w == UNPICKED_LABEL:
                            col_m.selectbox("Exact Method (+3 pts)", ["— Pick Winner First —"], index=0, key=f"m_disabled_{f['id']}", disabled=True)
                            col_r.write("—")
                        else:
                            method_opts = ["KO/TKO", "Decision"]
                            def_m = method_opts.index(existing["pick_method"]) if existing.get("pick_method") in method_opts else 0
                            pick_m = col_m.selectbox("Exact Method (+3 pts)", method_opts, index=def_m, key=f"m_{f['id']}", disabled=(pick_w == "Draw"))
                            if pick_w == "Draw":
                                pick_m, pick_r = "Draw", None
                                col_r.write("—")
                            elif pick_m == "KO/TKO":
                                def_r = int(existing["pick_round"]) if existing.get("pick_round") else 6
                                pick_r = col_r.number_input("Exact Round (+5 pts)", min_value=1, max_value=12, value=def_r, key=f"r_{f['id']}")
                            else:
                                pick_r = None
                                col_r.write("Points")
                            rows_to_save.append({"username": username, "pin": user_pw_packed, "league_code": league_code, "league_pin": invite_code, "fight_id": f["id"], "pick_winner": pick_w, "pick_method": pick_m, "pick_round": pick_r})
            unpicked_on_card = [vf for vf in visible_fights if vf["status"] == "OPEN" and not is_locked(vf["lock_time"]) and st.session_state.get(f"w_{vf['id']}", UNPICKED_LABEL) == UNPICKED_LABEL]
            if unpicked_on_card:
                st.warning(f"🆕 **{len(unpicked_on_card)} unpicked bout(s) remaining on this date!** Select a winner from the dropdown on any unpicked fight above so you don't miss out on points.")
            if st.button("🔒 Lock In My Fight Card Picks", type="primary", use_container_width=True, key="lock_in_picks_btn", disabled=(len(rows_to_save) == 0)):
                if supabase and rows_to_save:
                    supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id").execute()
                    record_league_member(league_code, username, all_leagues)
                    st.session_state["confirm_popup"] = {"player": username, "league": league_code, "invite": invite_code, "picks": rows_to_save}
                    st.session_state["next_page"] = "📋 My Current Picks"
                    st.rerun()
            st.info("🔔 **Check Back Before Ringwalk:** Undercard bouts are sometimes added closer to fight night — pop back in before the first bell so you don't miss extra points!")
            render_affiliate_banner()
            render_amazon_banner()
            if league_code == "GLOBAL":
                st.info("ℹ️ **Switching Dates:** Use the **Choose Fight Night Day & Date** dropdown at the top of the card to jump between fight nights!")
    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(popup_data["player"], popup_data["league"], popup_data["picks"], fight_lookup, popup_data.get("invite", ""))

elif selected_page == "📋 My Current Picks":
    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(popup_data["player"], popup_data["league"], popup_data["picks"], fight_lookup, popup_data.get("invite", ""))
    with st.form("my_picks_login_form"):
        mc1, mc2, mc3 = st.columns([2, 1.5, 1.1])
        in_check_user = mc1.text_input("Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
        in_check_pw = mc2.text_input("Your Personal Password", value=st.session_state.get("active_pw", ""), type="password", placeholder="Enter password").strip()
        mc3.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        login_clicked = mc3.form_submit_button("🔓 Unlock", type="primary", use_container_width=True)
    if login_clicked:
        st.session_state["active_user"] = in_check_user
        st.session_state["active_pw"] = in_check_pw
    check_user = st.session_state.get("active_user", "").strip()
    check_pw_in = st.session_state.get("active_pw", "").strip()
    if not check_user:
        st.info("👆 Enter your nickname and personal password above (then press Enter or click **Unlock**) to view your slip or manage your local predictor.")
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == check_user.lower()]
        stored_pw = my_rows[0].get("pin") if my_rows else hash_pw(st.session_state.get("active_pw", ""))
        user_local_leagues = get_user_local_leagues(check_user, all_picks, all_leagues)
        if my_rows and not check_pw(check_pw_in, stored_pw):
            st.warning(f"🔒 Enter the correct **Personal Password** for **{check_user}** to view or edit your picks (or reset it on the **Make Fight Picks** tab).")
        elif not my_rows and not user_local_leagues and not st.session_state.get("profile_confirmed"):
            st.info(f"No picks or local predictors found yet for **{check_user}**.")
            if st.button("🥊 Go Make Your Picks", type="primary", key="go_make_picks_btn"):
                st.session_state["next_page"] = "🥊 Make Fight Picks"
                st.rerun()

        else:
            default_lg = user_local_leagues[-1] if user_local_leagues else "GLOBAL"
            active_lg = st.session_state.get("active_league") or default_lg
            if active_lg == "GLOBAL" and user_local_leagues and not st.session_state.get("explicit_global"):
                active_lg = default_lg
            if user_local_leagues:
                has_global = any((p.get("league_code") or "GLOBAL").upper() == "GLOBAL" for p in my_rows)
                options_lg = (["GLOBAL"] if has_global else []) + user_local_leagues
                if active_lg not in options_lg:
                    options_lg.append(active_lg)
                if len(options_lg) > 1:
                    chosen_lg = st.selectbox("🏠 Switch Between Your Predictors:", options_lg, index=options_lg.index(active_lg), key="user_multi_lg_sel")
                    if chosen_lg != active_lg:
                        active_lg = chosen_lg
                        st.session_state["active_league"] = active_lg
                        st.session_state["explicit_global"] = (chosen_lg == "GLOBAL")
            league_info = all_leagues.get(active_lg, {})
            inv = league_info.get("invite_code", "")
            st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = check_user, check_pw_in, active_lg, inv, True
            if st.session_state.pop("just_created_league", False) and active_lg != "GLOBAL":
                st.success(f"🎉 Your Local Predictor **{active_lg}** is live! Download your Printable A4 Poster, QR Card, or share on WhatsApp & Social:")
                render_local_invite_kit(active_lg, inv, key_suffix="just_created", prize_note=league_info.get("prize_note", ""))
                st.divider()
            if my_rows and supabase:
                rec_configured = has_recovery_set(stored_pw)
                exp_label = "🛡️ Security & Recovery Word (Configured ✅)" if rec_configured else "⚠️ Set a Recovery Word (Recommended in case you forget your password)"
                with st.expander(exp_label, expanded=False):
                    with st.form("update_rec_word_form"):
                        new_rec_val = st.text_input("Memorable Recovery Word / Clue", placeholder="e.g. name of your first gym or favourite fighter").strip()
                        if st.form_submit_button("Save Recovery Word"):
                            if len(new_rec_val) < 2:
                                st.error("Please enter at least 2 characters.")
                            else:
                                supabase.table("picks").update({"pin": pack_pin_and_recovery(check_pw_in, new_rec_val)}).eq("username", my_rows[0]["username"]).execute()
                                st.session_state["active_rec"] = new_rec_val
                                st.success("✅ Recovery Word saved! You can use it anytime to reset your password.")
                                st.rerun()

            if active_lg != "GLOBAL" and league_info.get("creator_username", "").lower() == check_user.lower() and supabase:
                st.subheader(f"🛠️ Build & Manage Your Local Predictor ({active_lg})")
                roster = get_league_roster(active_lg, all_leagues, all_picks)
                picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").upper() == active_lg}
                roster_line = " &nbsp;•&nbsp; ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster])
                st.success(f"👥 **Joined Players ({len(roster)}):** {roster_line}  \n*(✅ Picks Locked In • ⏳ Picks Pending)*")
                st.write(f"Manual Entry Code: **`{inv}`** — or download your Printable A4 Pub/Gym Poster, QR Card & Social Links below:")
                with st.form("edit_prize_note_form"):
                    pr_c1, pr_c2 = st.columns([3, 1.2])
                    new_prize_txt = pr_c1.text_input("🏆 Offline Prize / Bragging Rights Note (Optional)", value=league_info.get("prize_note") or "", placeholder="e.g. Winner gets a free pint • Handled offline by host").strip()
                    pr_c2.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                    if pr_c2.form_submit_button("Save Prize Note", use_container_width=True):
                        safe_p = new_prize_txt[:80] if (new_prize_txt and is_clean_text(new_prize_txt, max_len=80)) else ""
                        supabase.table("leagues").update({"prize_note": safe_p}).eq("league_name", active_lg).execute()
                        st.success("Prize note updated!")
                        st.rerun()
                with st.expander(f"📲 QR Card (.png), Printable A4 Poster (.pdf) & Social Share for {active_lg}", expanded=True):
                    render_local_invite_kit(active_lg, inv, key_suffix="host_tools", prize_note=league_info.get("prize_note", ""))
                build_choice = st.radio("How do you want to build your fight card?", ["🌍 Choose from Upcoming Pro Fights (Auto-Graded)", "✍️ Create Your Own Custom / Local Bouts"], horizontal=True)
                if build_choice.startswith("🌍"):
                    pro_open = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] == "OPEN"]
                    current_selected = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
                    if not pro_open:
                        st.info("No pro fights available to select right now.")
                    else:
                        with st.form("select_pro_fights_form"):
                            st.write("Tick the Pro Fights you want included in your Local Predictor:")
                            new_selected = [pf["id"] for pf in pro_open if st.checkbox(f"**{pf['fighter_a']} vs {pf['fighter_b']}** ({format_fight_times(pf['lock_time'])})", value=(pf["id"] in current_selected), key=f"chk_{pf['id']}")]
                            if st.form_submit_button("✅ Save Selected Pro Fights to My Card", type="primary"):
                                supabase.table("leagues").update({"selected_fights": ",".join(new_selected)}).eq("league_name", active_lg).execute()
                                st.success(f"Saved {len(new_selected)} pro fights to **{active_lg}**! Click **Make Fight Picks** to enter your predictions.")
                                st.rerun()

                else:
                    with st.form("private_league_add_fight"):
                        ev_name = st.text_input("Event / Show Name", placeholder="e.g. Friday Night Club Show")
                        fc1, fc2 = st.columns(2)
                        fa, fb = fc1.text_input("Fighter A (Red Corner)", placeholder="e.g. Billy Smith"), fc2.text_input("Fighter B (Blue Corner)", placeholder="e.g. Tommy Jones")
                        fd1, fd2 = st.columns(2)
                        f_date, f_time = fd1.date_input("Fight Date"), fd2.time_input("Ringwalk Lock Time (UK Time)")
                        if st.form_submit_button("➕ Add Custom Bout to My Card", type="primary"):
                            if not (is_clean_text(ev_name) and is_clean_text(fa) and is_clean_text(fb)):
                                st.error("⚠️ Please enter clean, valid names (2–40 characters, no profanity).")
                            else:
                                lock_iso = datetime.combine(f_date, f_time).replace(tzinfo=ZoneInfo("Europe/London")).astimezone(timezone.utc).isoformat()
                                custom_id = f"custom-{active_lg.lower()}-{uuid.uuid4().hex[:8]}"
                                supabase.table("fights").insert({"id": custom_id, "event_name": ev_name.strip(), "fighter_a": fa.strip(), "fighter_b": fb.strip(), "lock_time": lock_iso, "status": "OPEN", "league_scope": active_lg}).execute()
                                st.success(f"Added **{fa} vs {fb}** to **{active_lg}**!")
                                st.rerun()
                local_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] != "FINISHED"]
                if local_open:
                    with st.expander("🏆 Grade Finished Custom Bout", expanded=True):
                        sel_local = st.selectbox("Select Custom Bout", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in local_open])
                        t_fight = next(f for f in local_open if f["id"].endswith(sel_local.split("(")[-1].replace(")", "")))
                        lc1, lc2, lc3 = st.columns([2, 2, 1])
                        lw, lm, lr = lc1.selectbox("Official Winner", [t_fight["fighter_a"], t_fight["fighter_b"], "Draw"], key="loc_w"), lc2.selectbox("Method", ["KO/TKO", "Decision", "Draw"], key="loc_m"), lc3.number_input("Round", min_value=1, max_value=12, value=3, key="loc_r")
                        if st.button("Publish Custom Result", key="pub_local_btn"):
                            supabase.table("fights").update({"status": "FINISHED", "actual_winner": lw, "actual_method": lm, "actual_round": lr if lm == "KO/TKO" else None}).eq("id", t_fight["id"]).execute()
                            st.success("Bout graded and leaderboard updated!")
                            st.rerun()
                local_all = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg]
                if local_all:
                    with st.expander("🗑️ Delete a Custom Bout", expanded=False):
                        del_label = st.selectbox("Select Bout to Remove", [f"{f['fighter_a']} vs {f['fighter_b']} [{f['status']}] ({f['id'][-8:]})" for f in local_all], key="del_local_sel")
                        del_fight = next(f for f in local_all if f["id"].endswith(del_label.split("(")[-1].replace(")", "")))
                        if st.button("Delete Selected Bout", key="del_local_btn"):
                            supabase.table("picks").delete().eq("fight_id", del_fight["id"]).execute()
                            supabase.table("fights").delete().eq("id", del_fight["id"]).execute()
                            st.success(f"Deleted **{del_fight['fighter_a']} vs {del_fight['fighter_b']}**!")
                            st.rerun()
                st.divider()

            st.subheader("📋 My Current Locked-In Picks")
            top_l, top_r = st.columns([3, 1.2])
            if active_lg == "GLOBAL":
                top_l.info(f"🌍 **Main Pro Fight Predictor** — Active Slip for **{check_user}**")
            else:
                top_l.success(f"🏠 Local Predictor: **{active_lg}** — Active Slip for **{check_user}**")
            if top_r.button("✏️ Go to Fight Card / Edit Picks", type="primary", use_container_width=True, key="edit_picks_nav_btn"):
                st.session_state["next_page"] = "🥊 Make Fight Picks"
                st.rerun()
            st.info("🔔 **Tip:** Undercard bouts are sometimes added closer to fight night — check back before ringwalk so you don't miss extra points!")
            if active_lg != "GLOBAL" and league_info.get("prize_note"):
                st.info(f"🏆 **Group Prize / Bragging Rights:** {league_info['prize_note']}  \n*(Handled offline by host • This site handles no money)*")
            if active_lg != "GLOBAL" and inv and league_info.get("creator_username", "").lower() != check_user.lower():
                with st.expander(f"📲 Share {active_lg} QR Card (.png), A4 Poster & Social Links", expanded=False):
                    render_local_invite_kit(active_lg, inv, key_suffix="member_slip", prize_note=league_info.get("prize_note", ""))
            display_rows = [p for p in my_rows if (p.get("league_code") or "GLOBAL").upper() == active_lg]
            if not display_rows:
                st.info("You haven't locked in picks for this predictor yet — build your card above (if hosting) and click **Go to Fight Card**!")
            else:
                with st.expander("📲 Share My Fight Night Picks (WhatsApp, X, Facebook & Telegram)", expanded=False):
                    share_txt = build_share_slip_text(check_user, active_lg, display_rows, fight_lookup, inv)
                    st.code(share_txt, language="text")
                    slip_link = build_local_invite_link(active_lg, inv) if (active_lg != "GLOBAL" and inv) else APP_SHARE_URL
                    sx_url, sfb_url, stg_url = build_social_urls(share_txt, slip_link)
                    sc1, sc2, sc3, sc4 = st.columns(4)
                    sc1.link_button("📲 WhatsApp", build_whatsapp_url(share_txt), use_container_width=True)
                    sc2.link_button("𝕏 X / Twitter", sx_url, use_container_width=True)
                    sc3.link_button("📘 Facebook", sfb_url, use_container_width=True)
                    sc4.link_button("✈️ Telegram", stg_url, use_container_width=True)
                for p in display_rows:
                    f = fight_lookup.get(p["fight_id"])
                    if not f:
                        continue
                    with st.container(border=True):
                        locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
                        m_txt = f" via **{p['pick_method']}**" if p.get("pick_method") not in [None, "Winner", "Winner Only"] else ""
                        rd_txt = f" (Round {p['pick_round']})" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                        col_info, col_status = st.columns([3, 1.5])
                        col_info.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}**")
                        col_info.write(f"Your Prediction: **{p['pick_winner']}**{m_txt}{rd_txt}")
                        if f["status"] == "FINISHED":
                            pts, _ = calculate_fight_points(p, f)
                            col_status.success(f"Finished (+{pts} pts)")
                        elif locked:
                            col_status.warning("🔒 Locked (In Play)")
                        else:
                            col_status.info("🟢 Open to Edit")
elif selected_page == "🏆 Leaderboard":
    st.subheader("Fight Night & Season Standings")
    col_m1, col_m2 = st.columns(2)
    board_mode = col_m1.radio("Which Predictor?", ["🌍 Main Pro Fight Predictor", "🏠 A Local Predictor"], horizontal=True)
    timeframe = col_m2.radio("Timeframe:", ["📅 This Weekend's Fight Night (Last 7 Days)", "🏆 All-Time Season Standings"], horizontal=True)
    filter_lg = "GLOBAL"
    if board_mode.startswith("🏠"):
        default_lg = st.session_state.get("active_league", "")
        if default_lg == "GLOBAL":
            default_lg = qp_league if qp_league != "GLOBAL" else ""
        filter_lg = st.text_input("Enter Local Predictor Name:", value=default_lg, placeholder="e.g. REDLIONPUB").strip().upper()
    if board_mode.startswith("🏠") and filter_lg and filter_lg in all_leagues:
        if all_leagues[filter_lg].get("prize_note"):
            st.info(f"🏆 **{filter_lg} Prize / Bragging Rights:** {all_leagues[filter_lg]['prize_note']}  \n*(Handled offline by host • This site handles no money)*")
    fight_crowd_winner_pct = {}
    for fid in fight_lookup:
        fp = [p for p in all_picks if p["fight_id"] == fid]
        if fp:
            fight_crowd_winner_pct[fid] = {w: sum(1 for x in fp if x["pick_winner"] == w) / len(fp) for w in {x["pick_winner"] for x in fp}}
    board, scoped_picks = {}, []
    if board_mode.startswith("🏠") and filter_lg and filter_lg in all_leagues:
        for member_name in get_league_roster(filter_lg, all_leagues, all_picks):
            board[member_name] = {"Player": member_name, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best_streak": 0, "_upsets": 0, "_has_picks": False}
    for p in all_picks:
        p_lg = p.get("league_code", "GLOBAL").upper()
        if (board_mode.startswith("🌍") and p_lg != "GLOBAL") or (board_mode.startswith("🏠") and (not filter_lg or p_lg != filter_lg)):
            continue
        scoped_picks.append(p)
        user = p["username"]
        existing_key = next((k for k in board if k.lower() == user.lower()), None)
        if not existing_key:
            board[user] = {"Player": user, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best_streak": 0, "_upsets": 0, "_has_picks": True}
            existing_key = user
        else:
            board[existing_key]["_has_picks"] = True
        f = fight_lookup.get(p["fight_id"])
        if f and f["status"] == "FINISHED":
            if timeframe.startswith("📅") and not is_within_last_7_days(f["lock_time"]):
                continue
            pts, is_exact = calculate_fight_points(p, f)
            board[existing_key]["Total Points"] += pts
            if pts > 0:
                board[existing_key]["_streak"] += 1
                board[existing_key]["_best_streak"] = max(board[existing_key]["_best_streak"], board[existing_key]["_streak"])
                if fight_crowd_winner_pct.get(f["id"], {}).get(p["pick_winner"], 1.0) < 0.25:
                    board[existing_key]["_upsets"] += 1
            else:
                board[existing_key]["_streak"] = 0
            if is_exact:
                board[existing_key]["Exact Calls"] += 1
    if board:
        rows_out = []
        for u_data in board.values():
            badges = []
            if not u_data["_has_picks"]:
                badges.append("⏳ Picks Pending")
            if u_data["_best_streak"] >= 3:
                badges.append(f"🔥 {u_data['_best_streak']}x Streak")
            if u_data["Exact Calls"] >= 2:
                badges.append("🎯 Sniper")
            if u_data["_upsets"] >= 1:
                badges.append("💎 Underdog Hunter")
            rows_out.append({"Player": u_data["Player"], "Status / Badges": " • ".join(badges) if badges else "✅ Picks In", "Exact Calls": u_data["Exact Calls"], "Total Points": u_data["Total Points"]})
        df = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls"], ascending=False).reset_index(drop=True)
        df.insert(0, "Rank", ["👑 #1 Winner" if i == 0 and df.loc[i, "Total Points"] > 0 else f"#{i + 1}" for i in range(len(df))])
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("Badges: 🔥 **3x Streak** (3+ winners in a row) • 🎯 **Sniper** (2+ exact round/method calls) • 💎 **Underdog Hunter** (won with <25% crowd backing)")
        player_names = sorted(list(board.keys()))
        if len(player_names) >= 2:
            with st.expander("🥊 Head-to-Head Rivalry Comparison (Compare Any Two Players)", expanded=False):
                h2h1, h2h2 = st.columns(2)
                p_one = h2h1.selectbox("Corner A Player", player_names, index=0, key="h2h_p1")
                p_two = h2h2.selectbox("Corner B Player", player_names, index=1, key="h2h_p2")
                if p_one != p_two:
                    p1_map = {x["fight_id"]: x for x in scoped_picks if x["username"].lower() == p_one.lower()}
                    p2_map = {x["fight_id"]: x for x in scoped_picks if x["username"].lower() == p_two.lower()}
                    shared_ids = [fid for fid in fight_lookup if fid in p1_map and fid in p2_map]
                    if not shared_ids:
                        st.info("These two players haven't picked on the same fights yet.")
                    else:
                        h2h_rows = []
                        for fid in shared_ids:
                            ft = fight_lookup[fid]
                            pk1, pk2 = p1_map[fid], p2_map[fid]
                            pts1, _ = calculate_fight_points(pk1, ft)
                            pts2, _ = calculate_fight_points(pk2, ft)
                            h2h_rows.append({"Bout": f"{ft['fighter_a']} vs {ft['fighter_b']}", p_one: f"{pk1['pick_winner']} ({pk1.get('pick_method', '')}) [{pts1} pts]", p_two: f"{pk2['pick_winner']} ({pk2.get('pick_method', '')}) [{pts2} pts]", "Match": "🤝 Agreed" if pk1["pick_winner"] == pk2["pick_winner"] else "⚔️ Rivals"})
                        st.dataframe(pd.DataFrame(h2h_rows), use_container_width=True, hide_index=True)
    else:
        if board_mode.startswith("🏠") and not filter_lg:
            st.info("👆 Type a Local Predictor Name above to see its standings.")
        else:
            st.info("No scored picks yet for this timeframe — results appear automatically as soon as fights finish!")
elif selected_page == "🔐 Promoter Admin":
    st.subheader("Master Admin Control & Full Site Overview")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == ADMIN_PASSWORD and supabase:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Fights", len(all_fights)); m2.metric("Local Predictors", len(all_leagues)); m3.metric("Active Players", len({p["username"] for p in all_picks})); m4.metric("Total Picks Made", len(all_picks))
        st.divider()
        with st.expander("🔄 Reset Leaderboard (Start a New Season)", expanded=False):
            st.warning("⚠️ This will clear all player picks and reset everyone's points back to 0.")
            confirm_reset = st.checkbox("Yes, I want to clear the leaderboard and reset all points to 0", key="confirm_lb_reset")
            if st.button("Reset Leaderboard Now", type="primary", disabled=not confirm_reset, key="adm_reset_lb_btn"):
                supabase.table("picks").delete().neq("username", "").execute(); st.success("Leaderboard reset!"); st.rerun()
        with st.expander("🏆 1. Grade Fight / Add Exact Method & Round Bonus", expanded=False):
            if all_fights:
                sel_label = st.selectbox("Select Fight", [f"{f['fighter_a']} vs {f['fighter_b']} [{f['status']}] ({f['id'][:8]})" for f in all_fights])
                target_f = next(f for f in all_fights if f["id"].startswith(sel_label.split("(")[-1].replace(")", "")))
                def_w = [target_f["fighter_a"], target_f["fighter_b"], "Draw"].index(target_f["actual_winner"]) if target_f.get("actual_winner") in [target_f["fighter_a"], target_f["fighter_b"], "Draw"] else 0
                act_w, act_m, act_r = st.selectbox("Official Winner", [target_f["fighter_a"], target_f["fighter_b"], "Draw"], index=def_w), st.selectbox("Winning Method", ["KO/TKO", "Decision", "Draw"]), st.number_input("Stoppage Round (if KO/TKO)", min_value=1, max_value=12, value=int(target_f["actual_round"]) if target_f.get("actual_round") else 7)
                if st.button("Save Official Result & Bonus Points", type="primary", key="adm_save_res_btn"):
                    supabase.table("fights").update({"status": "FINISHED", "actual_winner": act_w, "actual_method": act_m, "actual_round": act_r if act_m == "KO/TKO" else None}).eq("id", target_f["id"]).execute(); st.success("Updated!"); st.rerun()
        with st.expander("📋 1B. Set TV Broadcaster, Weight Division, Title Belts & Records", expanded=True):
            if all_fights:
                st.markdown("**📺 Quick-Set TV Broadcaster for All Fights on a Date:**")
                fight_dates = sorted({f["lock_time"][:10] for f in all_fights if f.get("lock_time")})
                bc1, bc2, bc3 = st.columns([1.4, 1.8, 1.2])
                sel_date = bc1.selectbox("Fight Date (YYYY-MM-DD)", fight_dates, key="bulk_tv_date")
                sel_tv = bc2.selectbox("TV Broadcaster", ["DAZN UK", "TNT Sports", "Sky Sports", "Amazon Prime Video UK", "Netflix", "BBC Sport", "Channel 5"], key="bulk_tv_net")
                bc3.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if bc3.button("Apply to Whole Card", type="primary", use_container_width=True, key="bulk_tv_btn"):
                    matching_ids = [f["id"] for f in all_fights if (f.get("lock_time") or "").startswith(sel_date)]
                    for mid in matching_ids:
                        supabase.table("fights").update({"event_name": f"Pro Fight Night • 📺 {sel_tv}"}).eq("id", mid).execute()
                    st.success(f"Updated {len(matching_ids)} bouts on {sel_date} to {sel_tv}!")
                    st.rerun()
                st.divider()
                st.markdown("**✏️ Edit Single Fight Event, Weight, Titles & Records:**")
                rec_lbl = st.selectbox("Select Fight to Update", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][:8]})" for f in all_fights], key="adm_rec_sel")
                rec_f = next(f for f in all_fights if f["id"].startswith(rec_lbl.split("(")[-1].replace(")", "")))
                new_ev = st.text_input("🏟️ Event / TV Broadcaster", value=rec_f.get("event_name") or "")
                wt1, wt2 = st.columns(2)
                new_wt = wt1.text_input("⚖️ Weight Division (e.g. Featherweight • 126 lbs)", value=rec_f.get("weight_class") or "")
                new_ti = wt2.text_input("🏆 Title Belt(s) (e.g. WBA World Title / British Title)", value=rec_f.get("title_info") or "")
                rc1, rc2 = st.columns(2)
                new_ra = rc1.text_input(f"🟥 {rec_f['fighter_a']} Record", value=(rec_f.get("record_a") or "").replace("Record TBC", ""), placeholder="e.g. 2-0-0 (1 KO)")
                new_rb = rc2.text_input(f"🟦 {rec_f['fighter_b']} Record", value=(rec_f.get("record_b") or "").replace("Record TBC", ""), placeholder="e.g. 5-1-0 (2 KOs)")
                if st.button("Save Event, Weight, Titles & Records", key="adm_save_rec_btn"):
                    supabase.table("fights").update({"event_name": new_ev.strip() or rec_f.get("event_name"), "weight_class": new_wt.strip(), "title_info": new_ti.strip(), "record_a": new_ra.strip(), "record_b": new_rb.strip()}).eq("id", rec_f["id"]).execute(); st.success("Updated!"); st.rerun()
        with st.expander(f"🥊 2. All Fights Created ({len(all_fights)})", expanded=False):
            if all_fights:
                st.dataframe(pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "weight_class", "title_info", "league_scope", "status", "lock_time"]], use_container_width=True, hide_index=True)
                del_f_label = st.selectbox("Select Any Fight to Delete", [f"{f['fighter_a']} vs {f['fighter_b']} [{f.get('league_scope', 'GLOBAL')}] ({f['id'][:8]})" for f in all_fights], key="adm_del_f")
                target_del_f = next(f for f in all_fights if f["id"].startswith(del_f_label.split("(")[-1].replace(")", "")))
                if st.button("🗑️ Delete Selected Fight & Its Picks", key="adm_del_f_btn"):
                    supabase.table("picks").delete().eq("fight_id", target_del_f["id"]).execute(); supabase.table("fights").delete().eq("id", target_del_f["id"]).execute(); st.success("Fight deleted!"); st.rerun()
        with st.expander(f"🏠 3. All Local Predictors Created ({len(all_leagues)})", expanded=False):
            if all_leagues:
                st.dataframe(pd.DataFrame(list(all_leagues.values())), use_container_width=True, hide_index=True)
                del_lg_name = st.selectbox("Select Local Predictor to Delete", sorted(list(all_leagues.keys())), key="adm_del_lg")
                if st.button("🗑️ Delete Local Predictor, Its Fights & Picks", key="adm_del_lg_btn"):
                    supabase.table("picks").delete().eq("league_code", del_lg_name).execute(); supabase.table("fights").delete().eq("league_scope", del_lg_name).execute(); supabase.table("leagues").delete().eq("league_name", del_lg_name).execute(); st.success("Deleted!"); st.rerun()
        with st.expander(f"📋 4. All Player Picks Submitted ({len(all_picks)})", expanded=False):
            if all_picks:
                fight_names = {f["id"]: f"{f['fighter_a']} vs {f['fighter_b']}" for f in all_fights}
                st.dataframe(pd.DataFrame([{"Player": p["username"], "Predictor": p.get("league_code", "GLOBAL"), "Bout": fight_names.get(p["fight_id"], p["fight_id"]), "Pick": p["pick_winner"], "Method": p.get("pick_method", ""), "Round": p.get("pick_round")} for p in all_picks]), use_container_width=True, hide_index=True)
                col_d1, col_d2 = st.columns(2)
                with col_d1:
                    pick_options = [f"#{idx + 1} | {p['username']} -> {fight_names.get(p['fight_id'], p['fight_id'])} ({p['pick_winner']})" for idx, p in enumerate(all_picks)]
                    sel_single = st.selectbox("Delete One Specific Pick", pick_options, key="del_one_pick")
                    if st.button("🗑️ Delete This Single Pick", key="adm_del_one_pick_btn"):
                        target_p = all_picks[int(sel_single.split("|")[0].replace("#", "").strip()) - 1]
                        supabase.table("picks").delete().eq("username", target_p["username"]).eq("fight_id", target_p["fight_id"]).execute(); st.success("Deleted!"); st.rerun()
                with col_d2:
                    bad_user = st.selectbox("Wipe Entire Player (All Picks)", sorted(list({p["username"] for p in all_picks})), key="del_whole_user")
                    if st.button("🗑️ Delete All Picks for Selected Player", key="adm_del_whole_user_btn"):
                        supabase.table("picks").delete().eq("username", bad_user).execute(); st.success("Removed!"); st.rerun()
        with st.expander("🔑 5. Reset a Player's Personal Password (Admin Override)", expanded=False):
            all_users_rst = sorted(list({p["username"] for p in all_picks}))
            if all_users_rst:
                adm_rst_user, adm_rst_pw = st.selectbox("Select Player", all_users_rst, key="adm_rst_user"), st.text_input("Set Temporary Password (6+ chars)", key="adm_rst_pw").strip()
                if st.button("Update Player Password", key="adm_rst_btn") and len(adm_rst_pw) >= 6:
                    supabase.table("picks").update({"pin": hash_pw(adm_rst_pw)}).eq("username", adm_rst_user).execute(); st.success("Password reset!"); st.rerun()
if TIP_JAR_URL:
    st.divider()
    t_col1, t_col2 = st.columns([3, 1.2])
    t_col1.markdown("🥊 **Enjoying the Free Boxing Predictor?** Help keep the servers & live odds running every fight night!")
    t_col2.link_button("🩹 Tip the Cutman", TIP_JAR_URL, use_container_width=True)
st.divider()
st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org")
st.markdown("📩 **Questions, Sponsorships or Password Help?** Email us at [freeboxingfightnightpredictor@gmail.com](mailto:freeboxingfightnightpredictor@gmail.com)")
