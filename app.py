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
import streamlit.components.v1 as components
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
    "<style>#MainMenu {visibility: hidden;} header {visibility: hidden;} footer {visibility: hidden;}"
    "div[data-testid='stVerticalBlockBorderWrapper'] {border-radius: 12px; border-color: rgba(255,255,255,0.15);}"
    ".promo-box {background: linear-gradient(135deg, #1e1e26 0%, #2a1818 100%); border: 1px solid #d97706; border-radius: 10px; padding: 14px 18px; margin: 12px 0;}"
    ".promo-box a {color: #fbbf24; font-weight: 700; text-decoration: none;}"
    ".invite-hero {background: linear-gradient(135deg, #14261c 0%, #1e293b 100%); border: 2px solid #22c55e; border-radius: 12px; padding: 18px 22px; margin-bottom: 16px;}"
    ".crowd-bar {display: flex; height: 10px; border-radius: 6px; overflow: hidden; margin: 6px 0 10px 0; background: #334155;}"
    ".badge-pill {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; margin-bottom: 6px;}"
    ".watch-bar {background: rgba(30, 41, 59, 0.75); border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 8px; padding: 6px 12px; margin: 4px 0 8px 0; font-size: 13px;}"
    ".watch-bar a {color: #38bdf8; font-weight: 700; text-decoration: none;}</style>"
)
st.markdown(css_styles, unsafe_allow_html=True)

def get_secret(key, default=""):
    try:
        return str(st.secrets[key]).strip()
    except Exception:
        return str(os.environ.get(key, default)).strip()
SUPABASE_URL = get_secret("SUPABASE_URL").rstrip("/")
SUPABASE_KEY = get_secret("SUPABASE_KEY")
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD", "RING2026")
APP_SHARE_URL = get_secret("APP_SHARE_URL", "https://streamlit.app").rstrip("/")
TIP_JAR_URL = get_secret("TIP_JAR_URL", "")
AFFILIATE_TITLE, AFFILIATE_TEXT, AFFILIATE_URL = get_secret("AFFILIATE_TITLE", ""), get_secret("AFFILIATE_TEXT", ""), get_secret("AFFILIATE_URL", "")
AMAZON_TITLE, AMAZON_TEXT, AMAZON_URL = get_secret("AMAZON_TITLE", ""), get_secret("AMAZON_TEXT", ""), get_secret("AMAZON_URL", "")
DAZN_AFFILIATE_URL = get_secret("DAZN_AFFILIATE_URL", "")
PRIME_VIDEO_URL = get_secret("PRIME_VIDEO_URL", "")
NOW_SPORTS_URL = get_secret("NOW_SPORTS_URL", "")
TNT_SPORTS_URL = get_secret("TNT_SPORTS_URL", "")
NOTIFY_EMAIL = get_secret("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com")
GMAIL_APP_PASSWORD = get_secret("GMAIL_APP_PASSWORD", "").replace(" ", "")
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
    return tuple(stored_val.split("|", 1)) if "|" in stored_val else (stored_val, "")

def check_pw(plain_pw, stored_val):
    if not stored_val or stored_val == "0000":
        return True
    stored_pw_hash, _ = unpack_pin_and_recovery(stored_val)
    return hash_pw(plain_pw) == stored_pw_hash or plain_pw == stored_pw_hash

def check_recovery_word(plain_word, stored_val):
    _, stored_rec_hash = unpack_pin_and_recovery(stored_val)
    return bool(plain_word and stored_rec_hash) and hash_pw(normalize_recovery(plain_word)) == stored_rec_hash

def has_recovery_set(stored_val):
    return bool(unpack_pin_and_recovery(stored_val)[1])

def generate_invite_code():
    return "BOX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

def build_local_invite_link(league_name, invite_code):
    base = APP_SHARE_URL.split("?")[0].rstrip("/")
    params = urllib.parse.urlencode({"embed": "true", "league": league_name.strip().upper(), "code": invite_code.strip().upper()})
    return f"{base}/?{params}"

def build_whatsapp_url(message):
    return "https://" + ".".join(["api", "whatsapp", "com"]) + "/send?" + urllib.parse.urlencode({"text": message})

def build_social_urls(message, target_url):
    q_txt = urllib.parse.urlencode({"text": message})
    q_fb = urllib.parse.urlencode({"u": target_url, "quote": message})
    q_tg = urllib.parse.urlencode({"url": target_url, "text": message})
    x_u = "https://" + ".".join(["twitter", "com"]) + "/intent/tweet?" + q_txt
    fb_u = "https://" + ".".join(["www", "facebook", "com"]) + "/sharer/sharer.php?" + q_fb
    tg_u = "https://" + ".".join(["t", "me"]) + "/share/url?" + q_tg
    return x_u, fb_u, tg_u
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
    for idx, (pts_lbl, desc_lbl) in enumerate([("5 PTS", "Correct Winner"), ("+3 PTS", "Exact Method (KO / Dec)"), ("+5 PTS", "Exact KO Round (1-12)"), ("15 PTS", "Exact Draw")]):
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
        st.download_button("📥 Download QR Card (.png)", data=png_bytes, file_name=f"{league_name.lower()}-boxing-qr.png", mime="image/png", use_container_width=True, key=f"dl_qr_{league_name}_{key_suffix}")
        st.download_button("🖨️ Printable A4 Poster (.pdf)", data=pdf_bytes, file_name=f"{league_name.lower()}-fight-night-poster.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{league_name}_{key_suffix}")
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
    st.markdown(f"<small>📊 <strong>Crowd Picks ({total} picks):</strong> 🟥 {pct_a}% {fight['fighter_a']} &nbsp;|&nbsp; 🟦 {pct_b}% {fight['fighter_b']}{draw_lbl}</small><div class='crowd-bar'><div style='width:{pct_a}%; background:#ef4444;'></div><div style='width:{pct_d}%; background:#94a3b8;'></div><div style='width:{pct_b}%; background:#3b82f6;'></div></div>", unsafe_allow_html=True)
    return {"a_pct": pct_a, "b_pct": pct_b, "d_pct": pct_d, "ko_pct": ko_pct, "dec_pct": dec_pct, "total": total}

UK_STD_FRACTIONS = [(1, 20), (1, 16), (1, 14), (1, 12), (1, 10), (1, 9), (1, 8), (1, 7), (1, 6), (1, 5), (2, 9), (1, 4), (2, 7), (3, 10), (1, 3), (4, 11), (2, 5), (4, 9), (1, 2), (8, 15), (4, 7), (8, 13), (4, 6), (8, 11), (4, 5), (5, 6), (10, 11), (1, 1), (11, 10), (6, 5), (5, 4), (11, 8), (6, 4), (13, 8), (7, 4), (15, 8), (2, 1), (9, 4), (5, 2), (11, 4), (3, 1), (10, 3), (7, 2), (4, 1), (9, 2), (5, 1), (11, 2), (6, 1), (13, 2), (7, 1), (15, 2), (8, 1), (17, 2), (9, 1), (10, 1), (11, 1), (12, 1), (14, 1), (16, 1), (18, 1), (20, 1), (22, 1), (25, 1), (28, 1), (33, 1), (40, 1), (50, 1), (66, 1), (80, 1), (100, 1)]

def format_uk_dual_odds(odds_str):
    clean = (odds_str or "").replace("Odds TBC", "").strip()
    if not clean:
        return "—"
    try:
        dec_val = float(clean.split()[0])
        if dec_val <= 1.01:
            return clean
        pct_part = f" ({clean.split('(')[1]}" if "(" in clean else ""
        num, den = min(UK_STD_FRACTIONS, key=lambda pair: abs((pair[0] / pair[1]) - (dec_val - 1.0)))
        frac_txt = "Evs" if (num == 1 and den == 1) else f"{num}/{den}"
        return f"{frac_txt} • {dec_val:.2f}{pct_part}"
    except Exception:
        return clean

def get_watch_info(event_name, fighter_a="", fighter_b=""):
    ev = (event_name or "").lower()
    if "dazn" in ev: return "Live on DAZN UK", DAZN_AFFILIATE_URL
    if "sky" in ev or "now" in ev: return "Live on Sky Sports / NOW", NOW_SPORTS_URL
    if "tnt" in ev or "discovery" in ev: return "Live on TNT Sports / discovery+", TNT_SPORTS_URL
    if "prime" in ev or "amazon" in ev: return "Live on Amazon Prime Video UK", PRIME_VIDEO_URL
    if "netflix" in ev: return "Live on Netflix", ""
    fallback_url = DAZN_AFFILIATE_URL or PRIME_VIDEO_URL or NOW_SPORTS_URL or TNT_SPORTS_URL
    return ("Check Live UK TV & Streaming", fallback_url) if fallback_url else ("", "")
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
    if info.get("creator_username") and info["creator_username"] != "SYSTEM":
        names[info["creator_username"].lower()] = info["creator_username"]
    for raw_m in (info.get("members") or "").split(","):
        if raw_m.strip():
            names[raw_m.strip().lower()] = raw_m.strip()
    for p in all_picks:
        if (p.get("league_code") or "").upper() == lg_key:
            names[p["username"].lower()] = p["username"]
    return sorted(names.values(), key=lambda x: x.lower())

def find_existing_nickname(username, all_picks, all_leagues):
    u_low = username.strip().lower()
    for p in all_picks:
        if p["username"].lower() == u_low:
            return p["username"], p.get("pin")
    for info in all_leagues.values():
        creator = (info.get("creator_username") or "").strip()
        if creator and creator != "SYSTEM" and creator.lower() == u_low:
            return creator, None
        for raw_m in (info.get("members") or "").split(","):
            if raw_m.strip().lower() == u_low:
                return raw_m.strip(), None
    return None, None

def record_league_member(league_name, username, all_leagues):
    if not supabase or not league_name:
        return
    lg_key = league_name.strip().upper()
    info = all_leagues.get(lg_key, {})
    existing = [x.strip() for x in (info.get("members") or "").split(",") if x.strip()]
    if username.lower() not in [x.lower() for x in existing]:
        existing.append(username)
        try:
            if lg_key in all_leagues:
                supabase.table("leagues").update({"members": ",".join(existing)}).eq("league_name", lg_key).execute()
            elif lg_key == "GLOBAL":
                supabase.table("leagues").insert({"league_name": "GLOBAL", "invite_code": "GLOBAL", "creator_username": "SYSTEM", "selected_fights": "", "prize_note": "", "members": ",".join(existing)}).execute()
        except Exception:
            pass
def get_user_local_leagues(username, all_picks, all_leagues):
    u_low = username.strip().lower()
    created = [lg for lg, info in all_leagues.items() if lg != "GLOBAL" and (info.get("creator_username") or "").lower() == u_low]
    member_of = [lg for lg, info in all_leagues.items() if lg != "GLOBAL" and u_low in [x.strip().lower() for x in (info.get("members") or "").split(",") if x.strip()]]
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

def compute_player_summary(user_rows, fight_lookup):
    total_pts, exact_cnt, scored_cnt, won_cnt, streak, best_streak = 0, 0, 0, 0, 0, 0
    for p in user_rows:
        f = fight_lookup.get(p["fight_id"])
        if f and f["status"] == "FINISHED":
            scored_cnt += 1
            pts, is_ex = calculate_fight_points(p, f)
            total_pts += pts
            if pts > 0:
                won_cnt += 1; streak += 1; best_streak = max(best_streak, streak)
            else:
                streak = 0
            if is_ex:
                exact_cnt += 1
    acc = round((won_cnt / scored_cnt) * 100) if scored_cnt > 0 else 0
    return {"pts": total_pts, "exact": exact_cnt, "acc": acc, "streak": best_streak, "scored": scored_cnt}

def render_affiliate_banner():
    if AFFILIATE_URL and AFFILIATE_TEXT:
        title = AFFILIATE_TITLE or "🔥 Fight Night Free Bet Offer (18+)"
        st.markdown(f"<div class='promo-box'><strong>{title}</strong><br/><span>{AFFILIATE_TEXT} — <a href='{AFFILIATE_URL}' target='_blank' rel='noopener noreferrer'>Claim Offer &rarr;</a></span><br/><small style='color:#9ca3af;'>18+ | T&Cs Apply | GambleAware.org</small></div>", unsafe_allow_html=True)

def render_amazon_banner():
    if AMAZON_URL and AMAZON_TEXT:
        title = AMAZON_TITLE or "🥊 Fight Night & Gym Gear Picks"
        st.markdown(f"<div class='promo-box'><strong>{title}</strong><br/><span>{AMAZON_TEXT} — <a href='{AMAZON_URL}' target='_blank' rel='noopener noreferrer'>Shop on Amazon UK &rarr;</a></span><br/><small style='color:#9ca3af;'>As an Amazon Associate I earn from qualifying purchases.</small></div>", unsafe_allow_html=True)
def get_all_registered_players(all_picks, all_leagues):
    players = {}
    for info in all_leagues.values():
        lg_name = info.get("league_name", "GLOBAL").upper()
        creator = (info.get("creator_username") or "").strip()
        if creator and creator != "SYSTEM":
            entry = players.setdefault(creator.lower(), {"Nickname": creator, "Leagues": set(), "Picks": 0})
            entry["Leagues"].add(lg_name)
        for raw_m in (info.get("members") or "").split(","):
            m_clean = raw_m.strip()
            if m_clean:
                entry = players.setdefault(m_clean.lower(), {"Nickname": m_clean, "Leagues": set(), "Picks": 0})
                entry["Leagues"].add(lg_name)
    for p in all_picks:
        u_clean = p["username"].strip()
        entry = players.setdefault(u_clean.lower(), {"Nickname": u_clean, "Leagues": set(), "Picks": 0})
        entry["Picks"] += 1
        entry["Leagues"].add((p.get("league_code") or "GLOBAL").upper())
    rows = []
    for v in sorted(players.values(), key=lambda x: (x["Picks"], x["Nickname"].lower()), reverse=True):
        rows.append({"Nickname": v["Nickname"], "Status": ("✅ Picks In" if v["Picks"] > 0 else "⏳ 0 Picks (Account Only)"), "Picks Count": v["Picks"], "Predictors": ", ".join(sorted(v["Leagues"])) or "GLOBAL"})
    return rows

def delete_player_completely(target_user, all_leagues):
    if not supabase or not target_user:
        return
    u_low = target_user.strip().lower()
    supabase.table("picks").delete().eq("username", target_user).execute()
    for lg_key, info in all_leagues.items():
        if lg_key != "GLOBAL" and (info.get("creator_username") or "").strip().lower() == u_low:
            supabase.table("picks").delete().eq("league_code", lg_key).execute()
            supabase.table("fights").delete().eq("league_scope", lg_key).execute()
            supabase.table("leagues").delete().eq("league_name", lg_key).execute()
        else:
            m_list = [x.strip() for x in (info.get("members") or "").split(",") if x.strip() and x.strip().lower() != u_low]
            supabase.table("leagues").update({"members": ",".join(m_list)}).eq("league_name", lg_key).execute()
def get_fights():
    return (supabase.table("fights").select("*").order("lock_time", desc=False).execute().data or []) if supabase else []

def get_all_picks():
    return (supabase.table("picks").select("*").execute().data or []) if supabase else []

def get_leagues():
    return {row["league_name"].upper(): row for row in (supabase.table("leagues").select("*").execute().data or [])} if supabase else {}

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
        st.link_button("🩹 Tip the Cutman", TIP_JAR_URL, use_container_width=True)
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
            st.markdown(f"<div class='invite-hero'><h3 style='margin:0 0 6px 0; color:#4ade80;'>🎟️ You've Been Invited to: {qp_league}</h3><p style='margin:0; color:#e2e8f0;'>Hosted by <strong>{host_name}</strong> • Private VIP Access Unlocked</p>{prize_sub}</div>", unsafe_allow_html=True)
            st.subheader("Create Your Player Account to Unlock the Fight Card")
            with st.form("direct_invite_signup_form"):
                d_col1, d_col2, d_col3 = st.columns([1.6, 1.4, 1.5])
                in_user = d_col1.text_input("Choose Your Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
                in_pw = d_col2.text_input("Create Personal Password (6+ chars)", value=st.session_state.get("active_pw", ""), type="password", placeholder="Protects your picks").strip()
                in_rec = d_col3.text_input("Recovery Word (Optional)", value=st.session_state.get("active_rec", ""), placeholder="e.g. favourite boxer").strip()
                direct_submitted = st.form_submit_button(f"🥊 Enter {qp_league} & Make My Picks", type="primary", use_container_width=True)
            if direct_submitted:
                taken_name, saved_pw = find_existing_nickname(in_user, all_picks, all_leagues)
                canonical_user = taken_name or in_user
                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif taken_name and (not saved_pw or not check_pw(in_pw, saved_pw)):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter your matching **Personal Password** to sign in, or choose a different nickname.")
                else:
                    if saved_pw and in_rec and supabase:
                        supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                    record_league_member(qp_league, canonical_user, all_leagues)
                    if not taken_name:
                        send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} ({qp_league})", f"New player '{canonical_user}' joined via VIP invite to '{qp_league}'.")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"] = canonical_user, in_pw, in_rec
                    st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = qp_league, invited_league_obj["invite_code"], True
                    st.rerun()
            if st.button("← Switch to Main Pro Predictor or Create Your Own League", key="bypass_invite_btn"):
                st.session_state["bypass_invite_landing"] = True
                st.rerun()
        else:
            st.subheader("Step 1: Choose Which Predictor You Want to Play")
            mode_options = ["🌍 Main Pro Fight Predictor (Open to Everyone)", "🏠 Join a Local Predictor (Have a Name & Password)", "➕ Create Your Own Local Predictor (Pick Pro Fights or Make Your Own Card)"]
            mode = st.radio("Select Mode:", mode_options, index=(1 if (qp_league and qp_league != "GLOBAL") else 0))
            if qp_league and qp_league != "GLOBAL" and not invited_league_obj:
                st.warning(f"⚠️ The invite link for **{qp_league}** was invalid or expired. Double-check the name and `BOX-...` code below.")
            with st.form("confirm_player_form"):
                p1, p2, p3 = st.columns([1.6, 1.4, 1.5])
                in_user = p1.text_input("Your Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
                in_pw = p2.text_input("Personal Password (6+ chars)", value=st.session_state.get("active_pw", ""), type="password", placeholder="Protects your nickname").strip()
                in_rec = p3.text_input("Recovery Word (Optional)", value=st.session_state.get("active_rec", ""), placeholder="e.g. favourite boxer / pet").strip()
                in_league, in_invite, in_prize = "GLOBAL", "", ""
                if mode.startswith("🏠"):
                    l1, l2 = st.columns(2)
                    in_league = l1.text_input("Local Predictor Name", value=qp_league if qp_league != "GLOBAL" else "", placeholder="e.g. ESSEXBOXING").strip().upper()
                    in_invite = l2.text_input("Unique Invite Password (Given by Creator)", value=qp_code, placeholder="e.g. BOX-A1B2C3").strip().upper()
                elif mode.startswith("➕"):
                    c1, c2 = st.columns(2)
                    in_league = c1.text_input("Unique Local Predictor Name", placeholder="e.g. REDLIONPUB or YORKHALL").strip().upper()
                    in_prize = c2.text_input("🏆 Offline Prize / Bragging Rights (Optional)", placeholder="e.g. £20 Bar Tab • Handled offline by host").strip()
                submitted = st.form_submit_button("✅ Confirm & Continue", type="primary", use_container_width=True)
            if submitted:
                taken_name, saved_pw = find_existing_nickname(in_user, all_picks, all_leagues)
                canonical_user = taken_name or in_user
                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif taken_name and (not saved_pw or not check_pw(in_pw, saved_pw)):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter your matching **Personal Password** to unlock it, or choose a different nickname.")
                elif mode.startswith("🏠"):
                    league_info = all_leagues.get(in_league)
                    if not in_league or not league_info:
                        st.error(f"⚠️ Local Predictor **{in_league}** was not found.")
                    elif in_invite != league_info["invite_code"].upper():
                        st.error(f"🔒 Incorrect Invite Password for **{in_league}**!")
                    else:
                        if saved_pw and in_rec and supabase:
                            supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                        record_league_member(in_league, canonical_user, all_leagues)
                        if not taken_name:
                            send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} ({in_league})", f"New player '{canonical_user}' joined Local Predictor '{in_league}'.")
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = canonical_user, in_pw, in_rec, in_league, league_info["invite_code"], True
                        st.rerun()
                elif mode.startswith("➕"):
                    if not is_clean_name(in_league) or in_league == "GLOBAL":
                        st.error("⚠️ Local Predictor Name must be 3–20 clean characters (and cannot be 'GLOBAL').")
                    elif in_league in all_leagues:
                        st.error(f"⚠️ The name **{in_league}** is already taken!")
                    elif supabase:
                        new_code = generate_invite_code()
                        clean_prize = in_prize[:80] if (in_prize and is_clean_text(in_prize, max_len=80)) else ""
                        supabase.table("leagues").insert({"league_name": in_league, "invite_code": new_code, "creator_username": canonical_user, "selected_fights": "", "prize_note": clean_prize, "members": canonical_user}).execute()
                        if saved_pw and in_rec:
                            supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                        send_admin_alert_email(f"🏠 New Local League Created: {in_league} by {canonical_user}", f"Host '{canonical_user}' created Local Predictor '{in_league}' (Code: {new_code}).")
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["just_created_league"], st.session_state["profile_confirmed"], st.session_state["next_page"] = canonical_user, in_pw, in_rec, in_league, new_code, True, True, "📋 My Current Picks"
                        st.rerun()
                else:
                    if saved_pw and in_rec and supabase:
                        supabase.table("picks").update({"pin": pack_pin_and_recovery(in_pw, in_rec)}).eq("username", canonical_user).execute()
                    if not taken_name:
                        record_league_member("GLOBAL", canonical_user, all_leagues)
                        send_admin_alert_email(f"🥊 New Player Signup: {canonical_user} (Main Pro Predictor)", f"New player '{canonical_user}' signed up to Main Pro Fight Predictor.")
                    user_lgs = get_user_local_leagues(canonical_user, all_picks, all_leagues)
                    auto_lg = user_lgs[-1] if user_lgs else "GLOBAL"
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = canonical_user, in_pw, in_rec, auto_lg, (all_leagues.get(auto_lg, {}).get("invite_code", "") if auto_lg != "GLOBAL" else ""), True
                    st.rerun()
            with st.expander("🔑 Forgot Nickname or Password?", expanded=False):
                t_find, t_reset = st.tabs(["🔍 Find My Nickname", "🔄 Reset My Password"])
                with t_find:
                    sq = st.text_input("Type part of your nickname (min 2 letters):", key="find_user_q").strip()
                    if len(sq) >= 2:
                        matches = [n for n in sorted({p["username"] for p in all_picks}) if sq.lower() in n.lower()]
                        if matches:
                            st.success("Matching player nicknames: " + ", ".join(f"**{m}**" for m in matches[:15]))
                        else:
                            st.info("No matching nicknames found yet.")
                with t_reset:
                    with st.form("self_reset_pw_form"):
                        r1, r2 = st.columns(2)
                        rst_user, rst_proof = r1.text_input("Your Exact Nickname").strip(), r2.text_input("Your Personal Recovery Word", type="password").strip()
                        r3, r4 = st.columns(2)
                        rst_new_pw, rst_new_rec = r3.text_input("New Personal Password (6+ chars)", type="password").strip(), r4.text_input("New Recovery Word (Optional)").strip()
                        if st.form_submit_button("Reset Password Now", type="primary"):
                            u_rows = [p for p in all_picks if p["username"].lower() == rst_user.lower()]
                            if not rst_user or not u_rows:
                                st.error("⚠️ Nickname not found.")
                            elif len(rst_new_pw) < 6:
                                st.error("⚠️ New password must be 6+ characters.")
                            elif not has_recovery_set(u_rows[0].get("pin", "")):
                                st.error("🔒 No Recovery Word set. Email **freeboxingfightnightpredictor@gmail.com** to request a reset.")
                            elif not check_recovery_word(rst_proof, u_rows[0].get("pin", "")):
                                st.error("🔒 Incorrect Recovery Word.")
                            elif supabase:
                                new_p = pack_pin_and_recovery(rst_new_pw, rst_new_rec) if rst_new_rec else f"{hash_pw(rst_new_pw)}|{unpack_pin_and_recovery(u_rows[0].get('pin', ''))[1]}"
                                supabase.table("picks").update({"pin": new_p}).eq("username", u_rows[0]["username"]).execute()
                                st.success("✅ Password updated!")
    else:
        username = st.session_state["active_user"]
        user_pw_packed = pack_pin_and_recovery(st.session_state["active_pw"], st.session_state.get("active_rec", ""))
        existing_user_rows = [p for p in all_picks if p["username"].lower() == username.lower()]
        if existing_user_rows and not st.session_state.get("active_rec"):
            _, ex_rec = unpack_pin_and_recovery(existing_user_rows[0].get("pin", ""))
            if ex_rec:
                user_pw_packed = f"{hash_pw(st.session_state['active_pw'])}|{ex_rec}"
        user_lgs = get_user_local_leagues(username, all_picks, all_leagues)
        league_code = st.session_state.get("active_league", "GLOBAL")
        if user_lgs:
            sw_opts = ["GLOBAL"] + user_lgs + ([league_code] if league_code not in (["GLOBAL"] + user_lgs) else [])
            picked_view = st.selectbox("🎯 Switch Active Predictor (Your Saved Leagues):", sw_opts, index=sw_opts.index(league_code), key="picks_top_lg_switcher")
            if picked_view != league_code:
                st.session_state["active_league"] = picked_view
                st.session_state["active_invite"] = all_leagues.get(picked_view, {}).get("invite_code", "") if picked_view != "GLOBAL" else ""
                st.rerun()
        invite_code = all_leagues.get(league_code, {}).get("invite_code", "") if league_code != "GLOBAL" else ""
        league_info = all_leagues.get(league_code, {})
        bar_l, bar_r = st.columns([3.5, 1])
        if league_code == "GLOBAL":
            bar_l.info(f"🌍 Playing: **Main Pro Fight Predictor** | Player: **{username}**")
        else:
            bar_l.success(f"🏠 Playing Local Predictor: **{league_code}** ({len(get_league_roster(league_code, all_leagues, all_picks))} players joined) | Player: **{username}**")
        if bar_r.button("🔄 Switch Player / Join New", use_container_width=True, key="switch_pred_btn"):
            st.session_state["profile_confirmed"] = False
            st.rerun()
        if league_code != "GLOBAL":
            if league_info.get("prize_note"):
                st.info(f"🏆 **Group Prize / Bragging Rights:** {league_info['prize_note']} *(Handled offline by host)*")
            roster = get_league_roster(league_code, all_leagues, all_picks)
            picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").upper() == league_code}
            with st.expander(f"👥 League Roster — Who's In {league_code} ({len(roster)} Players)", expanded=False):
                st.markdown(" &nbsp;•&nbsp; ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
                st.caption("✅ = Picks Locked In  |  ⏳ = Joined (Picks Pending)")
            if invite_code:
                with st.expander(f"📲 Invite Friends to {league_code} (QR Card, A4 Poster, WhatsApp & Social)", expanded=False):
                    render_local_invite_kit(league_code, invite_code, key_suffix="picks_page", prize_note=league_info.get("prize_note", ""))
        if league_code == "GLOBAL":
            pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
            all_available_fights = [f for f in pro_fights if f["status"] == "FINISHED" and is_within_last_7_days(f["lock_time"])] + [f for f in pro_fights if f["status"] == "OPEN" and not is_locked(f["lock_time"])]
        else:
            chosen_pro_ids = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
            all_available_fights = [f for f in all_fights if (f.get("league_scope") or "").upper() == league_code or f["id"] in chosen_pro_ids]
        if not all_available_fights:
            st.info("No fights on the current card — build your card on **My Current Picks** (if hosting) or check back soon!")
        else:
            user_picks = {p["fight_id"]: p for p in existing_user_rows}
            uk_tz = ZoneInfo("Europe/London")
            date_groups = {}
            for item in all_available_fights:
                try:
                    dt_uk = datetime.fromisoformat(item["lock_time"].replace("Z", "+00:00")).astimezone(uk_tz)
                    d_key, d_lbl = dt_uk.strftime("%Y-%m-%d"), dt_uk.strftime("%a %d %b %Y")
                except Exception:
                    d_key = d_lbl = (item.get("lock_time") or "TBC")[:10]
                date_groups.setdefault(d_key, {"label": d_lbl, "fights": []})["fights"].append(item)
            sorted_d_keys = sorted(date_groups.keys())
            today_uk_str = datetime.now(uk_tz).strftime("%Y-%m-%d")
            default_d_key = next((k for k in sorted_d_keys if k >= today_uk_str), sorted_d_keys[-1])
            date_options, key_by_option = [], {}
            for dk in sorted_d_keys:
                grp = date_groups[dk]
                u_cnt = sum(1 for x in grp["fights"] if x["status"] == "OPEN" and not is_locked(x["lock_time"]) and x["id"] not in user_picks)
                opt_str = f"📅 {grp['label']} ({len(grp['fights'])} bouts{' • 🆕 ' + str(u_cnt) + ' unpicked' if u_cnt > 0 else ' • ✅ All picked'})"
                date_options.append(opt_str)
                key_by_option[opt_str] = dk
            all_opt = f"🗓️ Show All Dates ({len(all_available_fights)} total bouts)"
            date_options.append(all_opt)
            key_by_option[all_opt] = "ALL"
            chosen_date_opt = st.selectbox("📅 Choose Fight Night Day & Date:", date_options, index=next((i for i, o in enumerate(date_options) if key_by_option[o] == default_d_key), 0), key=f"date_filter_{league_code}")
            visible_fights = all_available_fights if key_by_option[chosen_date_opt] == "ALL" else date_groups[key_by_option[chosen_date_opt]]["fights"]
            rows_to_save, UNPICKED_LABEL = [], "— Select Winner (Unpicked) —"
            open_visible = [vf for vf in visible_fights if vf["status"] == "OPEN" and not is_locked(vf["lock_time"])]
            h1, h2, h3 = st.columns([2.6, 1.2, 1.2])
            h1.subheader("Step 2: Pick Your Winners")
            if h2.button("🎲 Randomise Open", use_container_width=True, key="rnd_all_btn"):
                for vf in open_visible:
                    st.session_state[f"w_{vf['id']}"] = random.choice([vf["fighter_a"], vf["fighter_b"]])
                    st.session_state[f"m_{vf['id']}"] = random.choice(["KO/TKO", "Decision"])
                    st.session_state[f"r_{vf['id']}"] = random.randint(1, 12)
                st.rerun()
            if h3.button("🧹 Clear Unsaved", use_container_width=True, key="clr_all_btn"):
                for vf in open_visible:
                    if vf["id"] not in user_picks:
                        st.session_state[f"w_{vf['id']}"] = UNPICKED_LABEL
                st.rerun()
            if open_visible:
                done_cnt = sum(1 for vf in open_visible if st.session_state.get(f"w_{vf['id']}", user_picks.get(vf["id"], {}).get("pick_winner", UNPICKED_LABEL)) != UNPICKED_LABEL)
                st.progress(done_cnt / len(open_visible), text=f"📊 Card Progress: **{done_cnt} of {len(open_visible)}** open bouts picked on this view")
            for f in visible_fights:
                locked, existing = (f["status"] != "OPEN" or is_locked(f["lock_time"])), user_picks.get(f["id"], {})
                with st.container(border=True):
                    tb1, tb2 = st.columns([3, 1.3])
                    tb1.caption(f"🏟️ {f['event_name']} • Ringwalk: **{format_fight_times(f['lock_time'])}**")
                    u_pill = "<span class='badge-pill' style='background:#78350f; color:#fde68a; border:1px solid #f59e0b; margin-right:6px;'>🆕 UNPICKED</span>" if (not locked and not existing) else ""
                    tb2.markdown(f"<div style='text-align:right;'>{u_pill}{get_countdown_badge(f['lock_time'], f['status'])}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div style='margin:4px 0 6px 0; font-size:21px; font-weight:800;'><span style='background:#7f1d1d; color:#fca5a5; border:1px solid #ef4444; padding:2px 7px; border-radius:4px; font-size:11px; vertical-align:middle;'>RED</span> {f['fighter_a']} <span style='color:#9ca3af; font-size:15px; margin:0 6px;'>VS</span> <span style='background:#1e3a8a; color:#93c5fd; border:1px solid #3b82f6; padding:2px 7px; border-radius:4px; font-size:11px; vertical-align:middle;'>BLUE</span> {f['fighter_b']}</div>", unsafe_allow_html=True)
                    w_cls, t_inf = (f.get("weight_class") or "").strip(), (f.get("title_info") or "").strip()
                    if w_cls or t_inf:
                        st.markdown(f"<div style='margin-bottom:6px;'>{f'<span class=\"badge-pill\" style=\"background:#1e293b; color:#e2e8f0; border:1px solid #475569; margin-right:6px;\">⚖️ {w_cls}</span>' if w_cls else ''}{f'<span class=\"badge-pill\" style=\"background:#451a03; color:#fbbf24; border:1px solid #d97706;\">🏆 {t_inf}</span>' if t_inf else ''}</div>", unsafe_allow_html=True)
                    broadcaster, watch_url = get_watch_info(f.get("event_name"), f.get("fighter_a"), f.get("fighter_b"))
                    if broadcaster and f["status"] == "OPEN":
                        st.markdown(f"<div class='watch-bar'>📺 <strong>Where to Watch:</strong> <strong>{broadcaster}</strong>{f' — <a href=\"{watch_url}\" target=\"_blank\" rel=\"noopener noreferrer\">Stream / Sign Up Here &rarr;</a> <small style=\"color:#94a3b8;\">(Affiliate Link • 18+)</small>' if watch_url else ''}</div>", unsafe_allow_html=True)
                    c_stats = render_crowd_sentiment(f, all_picks)
                    with st.expander("📊 Tale of the Tape, Bookie Odds & Bout History", expanded=False):
                        rec_a, rec_b = (f.get("record_a") or "").replace("Record TBC", "").strip(), (f.get("record_b") or "").replace("Record TBC", "").strip()
                        t1, t2, t3 = st.columns(3)
                        t1.metric(f"🟥 {f['fighter_a']}", format_uk_dual_odds(f.get("odds_a")), f"Record: {rec_a}" if rec_a else f"Crowd: {c_stats['a_pct']}%")
                        t2.metric(f"🟦 {f['fighter_b']}", format_uk_dual_odds(f.get("odds_b")), f"Record: {rec_b}" if rec_b else f"Crowd: {c_stats['b_pct']}%")
                        t3.metric("💥 Crowd Method", f"{c_stats['ko_pct']}% KO / {c_stats['dec_pct']}% Dec", f"{c_stats['total']} picks")
                        g_host = "https://" + ".".join(["www", "google", "com"])
                        st.markdown(f"🔎 **Full Bout History:** [🟥 {f['fighter_a']} (BoxRec)]({g_host}/search?q={urllib.parse.quote(f['fighter_a'] + ' boxrec')}) • [🟦 {f['fighter_b']} (BoxRec)]({g_host}/search?q={urllib.parse.quote(f['fighter_b'] + ' boxrec')})")
                        st.caption("💡 Tip: Picking an underdog (<25% crowd backing) who wins earns you the **💎 Underdog Hunter** badge on the Leaderboard!")
                    if locked:
                        pts = calculate_fight_points(existing, f)[0] if existing else 0
                        if existing:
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
                        cw, cm, cr = st.columns([2.2, 1.8, 1])
                        w_opts = [UNPICKED_LABEL, f["fighter_a"], f["fighter_b"], "Draw"]
                        pick_w = cw.selectbox("Who Wins?", w_opts, index=(w_opts.index(existing["pick_winner"]) if existing.get("pick_winner") in w_opts else 0), key=f"w_{f['id']}")
                        if pick_w == UNPICKED_LABEL:
                            cm.selectbox("Exact Method (+3 pts)", ["— Pick Winner First —"], key=f"md_{f['id']}", disabled=True)
                            cr.write("—")
                        else:
                            m_opts = ["KO/TKO", "Decision"]
                            pick_m = cm.selectbox("Exact Method (+3 pts)", m_opts, index=(m_opts.index(existing["pick_method"]) if existing.get("pick_method") in m_opts else 0), key=f"m_{f['id']}", disabled=(pick_w == "Draw"))
                            if pick_w == "Draw":
                                pick_m, pick_r = "Draw", None
                                cr.write("—")
                            elif pick_m == "KO/TKO":
                                rd_opts = list(range(1, 13))
                                pick_r = cr.selectbox("Exact Round (+5 pts)", rd_opts, index=(rd_opts.index(int(existing["pick_round"])) if existing.get("pick_round") in rd_opts else 5), key=f"r_{f['id']}")
                            else:
                                pick_r = None
                                cr.write("Points")
                            rows_to_save.append({"username": username, "pin": user_pw_packed, "league_code": league_code, "league_pin": invite_code, "fight_id": f["id"], "pick_winner": pick_w, "pick_method": pick_m, "pick_round": pick_r})
            unpicked_on_card = [vf for vf in open_visible if st.session_state.get(f"w_{vf['id']}", UNPICKED_LABEL) == UNPICKED_LABEL]
            if unpicked_on_card:
                st.warning(f"🆕 **{len(unpicked_on_card)} unpicked bout(s) remaining on this date!** Select a winner from the dropdown on any unpicked fight above so you don't miss out on points.")
            if st.button("🔒 Lock In My Fight Card Picks", type="primary", use_container_width=True, key="lock_in_picks_btn", disabled=(len(rows_to_save) == 0)) and supabase:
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
        pd_pop = st.session_state.pop("confirm_popup")
        show_confirmation_modal(pd_pop["player"], pd_pop["league"], pd_pop["picks"], fight_lookup, pd_pop.get("invite", ""))
elif selected_page == "📋 My Current Picks":
    if "confirm_popup" in st.session_state:
        pd_pop = st.session_state.pop("confirm_popup")
        show_confirmation_modal(pd_pop["player"], pd_pop["league"], pd_pop["picks"], fight_lookup, pd_pop.get("invite", ""))
    with st.form("my_picks_login_form"):
        mc1, mc2, mc3 = st.columns([2, 1.5, 1.1])
        in_cu = mc1.text_input("Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
        in_cp = mc2.text_input("Your Personal Password", value=st.session_state.get("active_pw", ""), type="password", placeholder="Enter password").strip()
        mc3.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if mc3.form_submit_button("🔓 Unlock", type="primary", use_container_width=True):
            st.session_state["active_user"], st.session_state["active_pw"] = in_cu, in_cp
    check_user, check_pw_in = st.session_state.get("active_user", "").strip(), st.session_state.get("active_pw", "").strip()
    if not check_user:
        st.info("👆 Enter your nickname and personal password above to view your slip or manage your local predictor.")
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == check_user.lower()]
        user_lgs = get_user_local_leagues(check_user, all_picks, all_leagues)
        stored_pw = my_rows[0].get("pin") if my_rows else hash_pw(check_pw_in)
        if my_rows and not check_pw(check_pw_in, stored_pw):
            st.warning(f"🔒 Enter the correct **Personal Password** for **{check_user}**.")
        else:
            active_lg = st.session_state.get("active_league") or (user_lgs[-1] if user_lgs else "GLOBAL")
            if user_lgs:
                has_g = any((p.get("league_code") or "GLOBAL").upper() == "GLOBAL" for p in my_rows)
                opts_lg = (["GLOBAL"] if has_g else []) + user_lgs + ([active_lg] if active_lg not in ((["GLOBAL"] if has_g else []) + user_lgs) else [])
                if len(opts_lg) > 1:
                    active_lg = st.selectbox("🏠 Switch Between Your Predictors:", opts_lg, index=opts_lg.index(active_lg), key="user_multi_lg_sel")
                    st.session_state["active_league"] = active_lg
            league_info = all_leagues.get(active_lg, {})
            inv = league_info.get("invite_code", "")
            st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = check_user, check_pw_in, active_lg, inv, True
            if st.session_state.pop("just_created_league", False) and active_lg != "GLOBAL":
                st.success(f"🎉 Your Local Predictor **{active_lg}** is live! Download your A4 Poster, QR Card, or share below:")
                render_local_invite_kit(active_lg, inv, key_suffix="just_created", prize_note=league_info.get("prize_note", ""))
                st.divider()
            if my_rows and supabase:
                exp_lbl = "🛡️ Security & Recovery Word (Configured ✅)" if has_recovery_set(stored_pw) else "⚠️ Set a Recovery Word (Recommended in case you forget your password)"
                with st.expander(exp_lbl, expanded=False):
                    with st.form("update_rec_word_form"):
                        new_rec_val = st.text_input("Memorable Recovery Word / Clue", placeholder="e.g. name of your first gym or favourite fighter").strip()
                        if st.form_submit_button("Save Recovery Word") and len(new_rec_val) >= 2:
                            supabase.table("picks").update({"pin": pack_pin_and_recovery(check_pw_in, new_rec_val)}).eq("username", my_rows[0]["username"]).execute()
                            st.session_state["active_rec"] = new_rec_val
                            st.success("✅ Recovery Word saved!")
                            st.rerun()
            if active_lg != "GLOBAL" and league_info.get("creator_username", "").lower() == check_user.lower() and supabase:
                st.subheader(f"🛠️ Build & Manage Your Local Predictor ({active_lg})")
                roster = get_league_roster(active_lg, all_leagues, all_picks)
                picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").upper() == active_lg}
                st.success(f"👥 **Joined Players ({len(roster)}):** " + " • ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
                with st.form("edit_prize_note_form"):
                    pr_c1, pr_c2 = st.columns([3, 1.2])
                    new_prize = pr_c1.text_input("🏆 Offline Prize / Bragging Rights Note (Optional)", value=league_info.get("prize_note") or "", placeholder="e.g. Winner gets a free pint • Handled offline by host").strip()
                    pr_c2.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if pr_c2.form_submit_button("Save Prize Note", use_container_width=True):
                        supabase.table("leagues").update({"prize_note": new_prize[:80] if is_clean_text(new_prize, 80) else ""}).eq("league_name", active_lg).execute()
                        st.rerun()
                with st.expander(f"📲 QR Card (.png), Printable A4 Poster (.pdf) & Social Share for {active_lg}", expanded=True):
                    render_local_invite_kit(active_lg, inv, key_suffix="host_tools", prize_note=league_info.get("prize_note", ""))
                b_choice = st.radio("How do you want to build your fight card?", ["🌍 Choose from Upcoming Pro Fights (Auto-Graded)", "✍️ Create Your Own Custom / Local Bouts"], horizontal=True)
                if b_choice.startswith("🌍"):
                    pro_open = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] == "OPEN"]
                    cur_sel = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
                    with st.form("select_pro_fights_form"):
                        new_sel = [pf["id"] for pf in pro_open if st.checkbox(f"**{pf['fighter_a']} vs {pf['fighter_b']}** ({format_fight_times(pf['lock_time'])})", value=(pf["id"] in cur_sel), key=f"chk_{pf['id']}")]
                        if st.form_submit_button("✅ Save Selected Pro Fights to My Card", type="primary"):
                            supabase.table("leagues").update({"selected_fights": ",".join(new_sel)}).eq("league_name", active_lg).execute()
                            st.rerun()
                else:
                    with st.form("private_league_add_fight"):
                        ev_n = st.text_input("Event / Show Name", placeholder="e.g. Friday Night Club Show")
                        fc1, fc2 = st.columns(2); fa, fb = fc1.text_input("Fighter A (Red Corner)"), fc2.text_input("Fighter B (Blue Corner)")
                        fd1, fd2 = st.columns(2); f_dt, f_tm = fd1.date_input("Fight Date"), fd2.time_input("Ringwalk Lock Time (UK)")
                        if st.form_submit_button("➕ Add Custom Bout to My Card", type="primary") and is_clean_text(ev_n) and is_clean_text(fa) and is_clean_text(fb):
                            lock_iso = datetime.combine(f_dt, f_tm).replace(tzinfo=ZoneInfo("Europe/London")).astimezone(timezone.utc).isoformat()
                            supabase.table("fights").insert({"id": f"custom-{active_lg.lower()}-{uuid.uuid4().hex[:8]}", "event_name": ev_n.strip(), "fighter_a": fa.strip(), "fighter_b": fb.strip(), "lock_time": lock_iso, "status": "OPEN", "league_scope": active_lg}).execute()
                            st.rerun()
                loc_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] != "FINISHED"]
                if loc_open:
                    with st.expander("🏆 Grade Finished Custom Bout", expanded=True):
                        sl_loc = st.selectbox("Select Custom Bout", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in loc_open])
                        tf_loc = next(f for f in loc_open if f["id"].endswith(sl_loc.split("(")[-1].replace(")", "")))
                        lc1, lc2, lc3 = st.columns([2, 2, 1])
                        lw, lm, lr = lc1.selectbox("Winner", [tf_loc["fighter_a"], tf_loc["fighter_b"], "Draw"], key="loc_w"), lc2.selectbox("Method", ["KO/TKO", "Decision", "Draw"], key="loc_m"), lc3.selectbox("Round", list(range(1, 13)), index=2, key="loc_r")
                        if st.button("Publish Custom Result", key="pub_local_btn"):
                            supabase.table("fights").update({"status": "FINISHED", "actual_winner": lw, "actual_method": lm, "actual_round": lr if lm == "KO/TKO" else None}).eq("id", tf_loc["id"]).execute()
                            st.rerun()
                loc_all = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg]
                if loc_all:
                    with st.expander("🗑️ Delete a Custom Bout", expanded=False):
                        dl_lbl = st.selectbox("Select Bout to Remove", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in loc_all], key="del_loc_sel")
                        dl_f = next(f for f in loc_all if f["id"].endswith(dl_lbl.split("(")[-1].replace(")", "")))
                        if st.button("Delete Selected Bout", key="del_loc_btn"):
                            supabase.table("picks").delete().eq("fight_id", dl_f["id"]).execute(); supabase.table("fights").delete().eq("id", dl_f["id"]).execute()
                            st.rerun()
                st.divider()

            disp_rows = [p for p in my_rows if (p.get("league_code") or "GLOBAL").upper() == active_lg]
            if disp_rows:
                p_sum = compute_player_summary(disp_rows, fight_lookup)
                sm1, sm2, sm3, sm4 = st.columns(4)
                sm1.metric("🏆 Total Points", p_sum["pts"])
                sm2.metric("🎯 Exact Calls", p_sum["exact"])
                sm3.metric("📈 Win Accuracy", f"{p_sum['acc']}%" if p_sum["scored"] > 0 else "—")
                sm4.metric("🔥 Best Streak", f"{p_sum['streak']}x")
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
                st.info(f"🏆 **Group Prize / Bragging Rights:** {league_info['prize_note']} *(Handled offline by host)*")
            if active_lg != "GLOBAL" and inv and league_info.get("creator_username", "").lower() != check_user.lower():
                with st.expander(f"📲 Share {active_lg} QR Card (.png), A4 Poster & Social Links", expanded=False):
                    render_local_invite_kit(active_lg, inv, key_suffix="member_slip", prize_note=league_info.get("prize_note", ""))
            if not disp_rows:
                st.info("You haven't locked in picks for this predictor yet — click **Go to Fight Card** above!")
            else:
                with st.expander("📲 Share My Fight Night Picks (WhatsApp, X, Facebook & Telegram)", expanded=False):
                    s_txt = build_share_slip_text(check_user, active_lg, disp_rows, fight_lookup, inv)
                    st.code(s_txt, language="text")
                    s_lnk = build_local_invite_link(active_lg, inv) if (active_lg != "GLOBAL" and inv) else APP_SHARE_URL
                    sx_u, sfb_u, stg_u = build_social_urls(s_txt, s_lnk)
                    sc1, sc2, sc3, sc4 = st.columns(4)
                    sc1.link_button("📲 WhatsApp", build_whatsapp_url(s_txt), use_container_width=True)
                    sc2.link_button("𝕏 X", sx_u, use_container_width=True)
                    sc3.link_button("📘 Facebook", sfb_u, use_container_width=True)
                    sc4.link_button("✈️ Telegram", stg_u, use_container_width=True)
                for p in disp_rows:
                    f = fight_lookup.get(p["fight_id"])
                    if f:
                        with st.container(border=True):
                            ci, cs = st.columns([3, 1.5])
                            ci.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}** — Pick: **{p['pick_winner']}** ({p.get('pick_method', '')})")
                            if f["status"] == "FINISHED":
                                cs.success(f"Finished (+{calculate_fight_points(p, f)[0]} pts)")
                            elif is_locked(f["lock_time"]):
                                cs.warning("🔒 Locked (In Play)")
                            else:
                                cs.info("🟢 Open to Edit")

elif selected_page == "🏆 Leaderboard":
    st.subheader("Fight Night & Season Standings")
    cm1, cm2 = st.columns(2)
    b_mode = cm1.radio("Which Predictor?", ["🌍 Main Pro Fight Predictor", "🏠 A Local Predictor"], horizontal=True)
    t_frame = cm2.radio("Timeframe:", ["📅 This Weekend's Fight Night (Last 7 Days)", "🏆 All-Time Season Standings"], horizontal=True)
    def_lg = qp_league if (st.session_state.get("active_league", "GLOBAL") == "GLOBAL" and qp_league != "GLOBAL") else (st.session_state.get("active_league", "") if st.session_state.get("active_league") != "GLOBAL" else "")
    f_lg = st.text_input("Enter Local Predictor Name:", value=def_lg, placeholder="e.g. REDLIONPUB").strip().upper() if b_mode.startswith("🏠") else "GLOBAL"
    if b_mode.startswith("🏠") and f_lg in all_leagues and all_leagues[f_lg].get("prize_note"):
        st.info(f"🏆 **{f_lg} Prize / Bragging Rights:** {all_leagues[f_lg]['prize_note']} *(Handled offline by host)*")
    crowd_pct = {fid: {w: sum(1 for x in [p for p in all_picks if p["fight_id"] == fid] if x["pick_winner"] == w) / max(1, len([p for p in all_picks if p["fight_id"] == fid])) for w in {x["pick_winner"] for x in [p for p in all_picks if p["fight_id"] == fid]}} for fid in fight_lookup}
    board = {m: {"Player": m, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": False} for m in (get_league_roster(f_lg, all_leagues, all_picks) if (b_mode.startswith("🏠") and f_lg in all_leagues) else [])}
    scoped_picks = []
    for p in all_picks:
        p_lg = p.get("league_code", "GLOBAL").upper()
        if (b_mode.startswith("🌍") and p_lg != "GLOBAL") or (b_mode.startswith("🏠") and (not f_lg or p_lg != f_lg)):
            continue
        scoped_picks.append(p)
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": True})["_has"] = True
        f = fight_lookup.get(p["fight_id"])
        if f and f["status"] == "FINISHED" and not (t_frame.startswith("📅") and not is_within_last_7_days(f["lock_time"])):
            pts, ex = calculate_fight_points(p, f)
            board[ek]["Total Points"] += pts
            board[ek]["Exact Calls"] += (1 if ex else 0)
            if pts > 0:
                board[ek]["_streak"] += 1
                board[ek]["_best"] = max(board[ek]["_best"], board[ek]["_streak"])
                if crowd_pct.get(f["id"], {}).get(p["pick_winner"], 1.0) < 0.25:
                    board[ek]["_upsets"] += 1
            else:
                board[ek]["_streak"] = 0
    if board:
        rows_out = [{"Player": v["Player"], "Status / Badges": " • ".join((["⏳ Pending"] if not v["_has"] else []) + ([f"🔥 {v['_best']}x Streak"] if v["_best"] >= 3 else []) + (["🎯 Sniper"] if v["Exact Calls"] >= 2 else []) + (["💎 Underdog Hunter"] if v["_upsets"] >= 1 else [])) or "✅ Picks In", "Exact Calls": v["Exact Calls"], "Total Points": v["Total Points"]} for v in board.values()]
        df = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls"], ascending=False).reset_index(drop=True)
        df.insert(0, "Rank", ["👑 #1 Winner" if i == 0 and df.loc[i, "Total Points"] > 0 else f"#{i + 1}" for i in range(len(df))])
        st.dataframe(df, use_container_width=True, hide_index=True)
        p_names = sorted(list(board.keys()))
        if len(p_names) >= 2:
            with st.expander("🥊 Head-to-Head Rivalry Comparison", expanded=False):
                h1, h2 = st.columns(2)
                p1, p2 = h1.selectbox("Corner A", p_names, index=0, key="h2h1"), h2.selectbox("Corner B", p_names, index=1, key="h2h2")
                if p1 != p2:
                    m1, m2 = {x["fight_id"]: x for x in scoped_picks if x["username"].lower() == p1.lower()}, {x["fight_id"]: x for x in scoped_picks if x["username"].lower() == p2.lower()}
                    sh = [fid for fid in fight_lookup if fid in m1 and fid in m2]
                    if sh:
                        st.dataframe(pd.DataFrame([{"Bout": f"{fight_lookup[i]['fighter_a']} vs {fight_lookup[i]['fighter_b']}", p1: f"{m1[i]['pick_winner']} [{calculate_fight_points(m1[i], fight_lookup[i])[0]} pts]", p2: f"{m2[i]['pick_winner']} [{calculate_fight_points(m2[i], fight_lookup[i])[0]} pts]", "Match": "🤝 Agreed" if m1[i]["pick_winner"] == m2[i]["pick_winner"] else "⚔️ Rivals"} for i in sh]), use_container_width=True, hide_index=True)
    else:
        st.info("No scored picks yet for this predictor/timeframe.")

elif selected_page == "🔐 Promoter Admin":
    st.subheader("Master Admin Control & Full Site Overview")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == ADMIN_PASSWORD and supabase:
        reg_players = get_all_registered_players(all_picks, all_leagues)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Fights", len(all_fights)); m2.metric("Local Predictors", len([k for k in all_leagues if k != "GLOBAL"])); m3.metric("Registered Accounts", len(reg_players)); m4.metric("Total Picks", len(all_picks))
        with st.expander("➕ 1. Add Missing Pro Fight to Main Card", expanded=False):
            with st.form("adm_add_pro_fight_form"):
                a_ev = st.text_input("Event / TV Broadcaster", value="Pro Fight Night • 📺 DAZN UK")
                ac1, ac2 = st.columns(2); a_fa, a_fb = ac1.text_input("Fighter A (Red Corner)"), ac2.text_input("Fighter B (Blue Corner)")
                aw1, aw2 = st.columns(2); a_wt, a_ti = aw1.text_input("Weight Division (Optional)"), aw2.text_input("Title Belt(s) (Optional)")
                ad1, ad2 = st.columns(2); a_dt, a_tm = ad1.date_input("Fight Date"), ad2.time_input("Ringwalk Lock Time (UK)")
                if st.form_submit_button("➕ Publish Bout to Main Card", type="primary") and a_fa.strip() and a_fb.strip():
                    lock_iso = datetime.combine(a_dt, a_tm).replace(tzinfo=ZoneInfo("Europe/London")).astimezone(timezone.utc).isoformat()
                    supabase.table("fights").insert({"id": f"pro-{uuid.uuid4().hex[:10]}", "event_name": a_ev.strip(), "fighter_a": a_fa.strip(), "fighter_b": a_fb.strip(), "weight_class": a_wt.strip(), "title_info": a_ti.strip(), "lock_time": lock_iso, "status": "OPEN", "league_scope": "GLOBAL"}).execute()
                    st.success(f"Added **{a_fa} vs {a_fb}**!"); st.rerun()
        with st.expander("🏆 2. Grade Fight & Award Bonus Points", expanded=False):
            if all_fights:
                sl = st.selectbox("Select Fight", [f"{f['fighter_a']} vs {f['fighter_b']} [{f['status']}] ({f['id'][:8]})" for f in all_fights])
                tf = next(f for f in all_fights if f["id"].startswith(sl.split("(")[-1].replace(")", "")))
                aw, am, ar = st.selectbox("Official Winner", [tf["fighter_a"], tf["fighter_b"], "Draw"]), st.selectbox("Winning Method", ["KO/TKO", "Decision", "Draw"]), st.selectbox("Stoppage Round", list(range(1, 13)), index=6)
                if st.button("Save Official Result & Bonus Points", type="primary"):
                    supabase.table("fights").update({"status": "FINISHED", "actual_winner": aw, "actual_method": am, "actual_round": ar if am == "KO/TKO" else None}).eq("id", tf["id"]).execute(); st.rerun()
        with st.expander("📋 3. Edit TV Broadcaster, Weight Division, Title Belts & Records", expanded=False):
            if all_fights:
                fdates = sorted({f["lock_time"][:10] for f in all_fights if f.get("lock_time")}); bc1, bc2, bc3 = st.columns([1.4, 1.8, 1.2])
                s_dt, s_tv = bc1.selectbox("Date", fdates, key="adm_bulk_dt"), bc2.selectbox("TV Broadcaster", ["DAZN UK", "TNT Sports", "Sky Sports", "Amazon Prime Video UK", "Netflix"], key="adm_bulk_tv")
                if bc3.button("Apply to Whole Card", type="primary"):
                    for f in all_fights:
                        if (f.get("lock_time") or "").startswith(s_dt): supabase.table("fights").update({"event_name": f"Pro Fight Night • 📺 {s_tv}"}).eq("id", f["id"]).execute()
                    st.rerun()
                rl = st.selectbox("Edit Single Bout", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][:8]})" for f in all_fights]); rf = next(f for f in all_fights if f["id"].startswith(rl.split("(")[-1].replace(")", "")))
                nev, nwt, nti, nra, nrb = st.text_input("Event / TV", value=rf.get("event_name") or ""), st.text_input("Weight Division", value=rf.get("weight_class") or ""), st.text_input("Title Belt(s)", value=rf.get("title_info") or ""), st.text_input(f"{rf['fighter_a']} Record", value=rf.get("record_a") or ""), st.text_input(f"{rf['fighter_b']} Record", value=rf.get("record_b") or "")
                if st.button("Save Bout Details"): supabase.table("fights").update({"event_name": nev.strip(), "weight_class": nwt.strip(), "title_info": nti.strip(), "record_a": nra.strip(), "record_b": nrb.strip()}).eq("id", rf["id"]).execute(); st.rerun()

        with st.expander(f"👥 4. All Registered Players ({len(reg_players)} Accounts — Including 0 Picks)", expanded=True):
            if reg_players:
                df_reg = pd.DataFrame(reg_players)
                st.dataframe(df_reg, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Registered Players CSV", df_reg.to_csv(index=False).encode("utf-8"), "registered-players.csv", "text/csv", key="exp_reg_csv")
                del_acct = st.selectbox("Select Player Account to Delete Completely", [r["Nickname"] for r in reg_players], key="adm_del_acct_sel")
                if st.button("🗑️ Completely Delete Player Account (Frees Nickname)", type="primary", key="adm_del_acct_btn"):
                    delete_player_completely(del_acct, all_leagues)
                    st.success(f"Deleted **{del_acct}** completely from the system!")
                    st.rerun()
        with st.expander("🔑 5. Reset a Player's Personal Password", expanded=False):
            u_rst = sorted(list({p["username"] for p in all_picks}))
            if u_rst:
                au = st.selectbox("Select Player (With Saved Picks)", u_rst, key="adm_rst_u")
                ap = st.text_input("Temporary Password (6+ chars)", key="adm_rst_p").strip()
                if st.button("Update Player Password", key="adm_rst_btn") and len(ap) >= 6:
                    supabase.table("picks").update({"pin": hash_pw(ap)}).eq("username", au).execute()
                    st.success("Password reset!")
                    st.rerun()
        with st.expander(f"🥊 6. All Fights Created ({len(all_fights)})", expanded=False):
            if all_fights:
                df_f = pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "weight_class", "title_info", "league_scope", "status", "lock_time"]]
                st.dataframe(df_f, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Fights CSV", df_f.to_csv(index=False).encode("utf-8"), "fights-export.csv", "text/csv", key="exp_f_csv")
                df_lbl = st.selectbox("Select Fight to Delete", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][:8]})" for f in all_fights], key="adm_del_f_sel")
                df_obj = next(f for f in all_fights if f["id"].startswith(df_lbl.split("(")[-1].replace(")", "")))
                if st.button("🗑️ Delete Selected Fight & Its Picks", key="adm_del_f_btn"):
                    supabase.table("picks").delete().eq("fight_id", df_obj["id"]).execute()
                    supabase.table("fights").delete().eq("id", df_obj["id"]).execute()
                    st.rerun()

        with st.expander(f"🏠 7. All Local Predictors Created ({len([k for k in all_leagues if k != 'GLOBAL'])})", expanded=False):
            local_keys = sorted([k for k in all_leagues.keys() if k != "GLOBAL"])
            if local_keys:
                df_l = pd.DataFrame([all_leagues[k] for k in local_keys])
                st.dataframe(df_l, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Leagues CSV", df_l.to_csv(index=False).encode("utf-8"), "leagues-export.csv", "text/csv", key="exp_l_csv")
                dl_lg = st.selectbox("Select Local Predictor to Delete", local_keys, key="adm_del_lg_sel")
                if st.button("🗑️ Delete Local Predictor, Its Fights & Picks", key="adm_del_lg_btn"):
                    supabase.table("picks").delete().eq("league_code", dl_lg).execute()
                    supabase.table("fights").delete().eq("league_scope", dl_lg).execute()
                    supabase.table("leagues").delete().eq("league_name", dl_lg).execute()
                    st.rerun()
        with st.expander(f"📋 8. All Player Picks Submitted ({len(all_picks)})", expanded=False):
            if all_picks:
                f_names = {f["id"]: f"{f['fighter_a']} vs {f['fighter_b']}" for f in all_fights}
                df_p = pd.DataFrame([{"Player": p["username"], "Predictor": p.get("league_code", "GLOBAL"), "Bout": f_names.get(p["fight_id"], p["fight_id"]), "Pick": p["pick_winner"], "Method": p.get("pick_method", ""), "Round": p.get("pick_round")} for p in all_picks])
                st.dataframe(df_p, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Picks CSV", df_p.to_csv(index=False).encode("utf-8"), "picks-export.csv", "text/csv", key="exp_p_csv")
                p_opts = [f"#{i + 1} | {p['username']} -> {f_names.get(p['fight_id'], p['fight_id'])} ({p['pick_winner']})" for i, p in enumerate(all_picks)]
                sel_s = st.selectbox("Delete One Specific Pick", p_opts, key="del_one_pick")
                if st.button("🗑️ Delete This Single Pick", key="adm_del_one_pick_btn"):
                    tp = all_picks[int(sel_s.split("|")[0].replace("#", "").strip()) - 1]
                    supabase.table("picks").delete().eq("username", tp["username"]).eq("fight_id", tp["fight_id"]).execute()
                    st.rerun()
        with st.expander("🔄 9. Reset Season Leaderboard (Clear All Picks Only)", expanded=False):
            if st.checkbox("Yes, clear all player picks and reset points to 0", key="confirm_lb_reset") and st.button("Reset Leaderboard Now", type="primary"):
                supabase.table("picks").delete().neq("username", "").execute()
                st.rerun()

components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');if(!i.dataset.kb){i.dataset.kb='1';i.addEventListener('focus',()=>i.blur());}});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
if TIP_JAR_URL:
    st.divider(); tc1, tc2 = st.columns([3, 1.2]); tc1.markdown("🥊 **Enjoying the Free Boxing Predictor?** Help keep the servers & live odds running every fight night!"); tc2.link_button("🩹 Tip the Cutman", TIP_JAR_URL, use_container_width=True)
st.divider()
st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org")
st.markdown("📩 **Questions, Sponsorships or Password Help?** Email us at [freeboxingfightnightpredictor@gmail.com](mailto:freeboxingfightnightpredictor@gmail.com)")
