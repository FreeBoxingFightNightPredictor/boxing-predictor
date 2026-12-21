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
    "div[data-testid='stVerticalBlockBorderWrapper'] {border-radius: 14px; border-color: rgba(255,255,255,0.16); padding: 4px;}"
    "button[kind='pills'], button[kind='segmented_control'] {min-height: 40px !important; font-weight: 700 !important;}"
    ".promo-box {background: linear-gradient(135deg, #1e1e26 0%, #2a1818 100%); border: 1px solid #d97706; border-radius: 10px; padding: 14px 18px; margin: 12px 0;}"
    ".promo-box a {color: #fbbf24; font-weight: 700; text-decoration: none;}"
    ".invite-hero {background: linear-gradient(135deg, #14261c 0%, #1e293b 100%); border: 2px solid #22c55e; border-radius: 12px; padding: 18px 22px; margin-bottom: 16px;}"
    ".crowd-bar {display: flex; height: 10px; border-radius: 6px; overflow: hidden; margin: 6px 0 10px 0; background: #334155;}"
    ".badge-pill {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; margin-bottom: 6px;}</style>"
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
    if status == "CANCELLED":
        return "<span class='badge-pill' style='background:#334155; color:#cbd5e1;'>🚫 Cancelled / Void</span>"
    if status == "FINISHED":
        return "<span class='badge-pill' style='background:#1e3a8a; color:#93c5fd;'>🏁 Official Result In</span>"
    try:
        dt = datetime.fromisoformat(str(lock_iso).replace(" ", "T").replace("Z", "+00:00"))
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
        st.caption("📊 **Crowd Sentiment:** Be the first to tap a winner on this bout!")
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
def calculate_fight_points(pick, fight):
    if (fight.get("status") or "").strip().upper() != "FINISHED" or not fight.get("actual_winner") or (fight.get("actual_winner") or "").strip().lower() == "cancelled":
        return 0, False
    w_pick = (pick.get("pick_winner") or "").strip().lower()
    m_pick = (pick.get("pick_method") or "Winner Only").strip()
    r_pick = pick.get("pick_round")
    w_act = (fight.get("actual_winner") or "").strip().lower()
    m_act = (fight.get("actual_method") or "Official Result").strip()
    r_act = fight.get("actual_round")
    if w_pick == "draw" and w_act == "draw":
        return 15, True
    if w_pick != w_act:
        return 0, False
    pts, perfect = 5, False
    if m_act in ["KO/TKO", "Decision"] and m_pick == m_act:
        pts += 3
        if m_act == "KO/TKO" and str(r_pick) == str(r_act):
            pts, perfect = pts + 5, True
        elif m_act == "Decision":
            perfect = True
    return pts, perfect

def is_locked(lock_iso):
    try:
        return datetime.now(timezone.utc) >= datetime.fromisoformat(str(lock_iso).replace(" ", "T").replace("Z", "+00:00"))
    except Exception:
        return False

def format_fight_times(lock_iso):
    try:
        dt_utc = datetime.fromisoformat(str(lock_iso).replace(" ", "T").replace("Z", "+00:00"))
        uk_str = dt_utc.astimezone(ZoneInfo("Europe/London")).strftime("%a %d %b, %H:%M UK")
        et_str = dt_utc.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M ET")
        pt_str = dt_utc.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%H:%M PT")
        return f"🕒 {uk_str} | {et_str} | {pt_str}"
    except Exception:
        return str(lock_iso).replace("T", " ")[:16] + " UTC"

def is_within_last_365_days(lock_iso):
    try:
        return datetime.fromisoformat(str(lock_iso).replace(" ", "T").replace("Z", "+00:00")) >= (datetime.now(timezone.utc) - timedelta(days=365))
    except Exception:
        return True
def is_current_season(lock_iso):
    try:
        uk_now = datetime.now(ZoneInfo("Europe/London"))
        dt_uk = datetime.fromisoformat(str(lock_iso).replace(" ", "T").replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London"))
        return dt_uk.year == uk_now.year
    except Exception:
        return True

def is_clean_name(text):
    clean_check = text.replace(" ", "").replace("_", "").replace("-", "")
    return 3 <= len(text) <= 20 and clean_check.isalnum() and not profanity.contains_profanity(text)

def is_clean_text(text, max_len=40):
    return 2 <= len(text) <= max_len and not profanity.contains_profanity(text)

def parse_member_token(raw_tok):
    t = raw_tok.strip()
    if t.startswith("AUTH:"):
        parts = t.split(":", 2)
        return (parts[1].strip(), parts[2].strip()) if len(parts) == 3 else (parts[1].strip(), None)
    return t, None

def get_league_roster(league_name, all_leagues, all_picks):
    lg_key = league_name.strip().upper()
    info = all_leagues.get(lg_key, {})
    names = {}
    if info.get("creator_username") and info["creator_username"] != "SYSTEM":
        names[info["creator_username"].lower()] = info["creator_username"]
    for raw_m in (info.get("members") or "").split(","):
        m_name, _ = parse_member_token(raw_m)
        if m_name:
            names[m_name.lower()] = m_name
    for p in all_picks:
        if (p.get("league_code") or "").strip().upper() == lg_key:
            names[p["username"].lower()] = p["username"]
    return sorted(names.values(), key=lambda x: x.lower())

def find_existing_nickname(username, all_picks, all_leagues):
    u_low = username.strip().lower()
    for p in all_picks:
        if p["username"].lower() == u_low:
            return p["username"], p.get("pin")
    for info in all_leagues.values():
        for raw_m in (info.get("members") or "").split(","):
            m_name, m_pw = parse_member_token(raw_m)
            if m_name and m_name.lower() == u_low and m_pw:
                return m_name, m_pw
    for info in all_leagues.values():
        creator = (info.get("creator_username") or "").strip()
        if creator and creator != "SYSTEM" and creator.lower() == u_low:
            return creator, None
        for raw_m in (info.get("members") or "").split(","):
            m_name, _ = parse_member_token(raw_m)
            if m_name and m_name.lower() == u_low:
                return m_name, None
    return None, None
def update_member_auth_tokens(username, new_packed_pw, all_leagues):
    if not supabase or not username:
        return
    u_low = username.strip().lower()
    for lg_key, info in all_leagues.items():
        existing = [x.strip() for x in (info.get("members") or "").split(",") if x.strip()]
        changed = False
        for i, tok in enumerate(existing):
            m_name, _ = parse_member_token(tok)
            if m_name and m_name.lower() == u_low:
                existing[i] = f"AUTH:{m_name}:{new_packed_pw}"
                changed = True
        if changed:
            try:
                supabase.table("leagues").update({"members": ",".join(existing)}).eq("league_name", lg_key).execute()
            except Exception:
                pass

def record_league_member(league_name, username, all_leagues, packed_pw=""):
    if not supabase or not league_name:
        return
    lg_key = league_name.strip().upper()
    info = all_leagues.get(lg_key, {})
    existing = [x.strip() for x in (info.get("members") or "").split(",") if x.strip()]
    new_tok = f"AUTH:{username}:{packed_pw}" if packed_pw else username
    idx = next((i for i, x in enumerate(existing) if parse_member_token(x)[0].lower() == username.lower()), None)
    if idx is None:
        existing.append(new_tok)
    elif packed_pw and not existing[idx].startswith("AUTH:"):
        existing[idx] = new_tok
    else:
        return
    try:
        if lg_key in all_leagues:
            supabase.table("leagues").update({"members": ",".join(existing)}).eq("league_name", lg_key).execute()
        elif lg_key == "GLOBAL":
            supabase.table("leagues").insert({"league_name": "GLOBAL", "invite_code": "GLOBAL", "creator_username": "SYSTEM", "selected_fights": "", "prize_note": "", "members": ",".join(existing)}).execute()
        clear_db_cache()
    except Exception:
        pass
def get_user_local_leagues(username, all_picks, all_leagues):
    u_low = username.strip().lower()
    created = [lg for lg, info in all_leagues.items() if lg != "GLOBAL" and (info.get("creator_username") or "").lower() == u_low]
    member_of = [lg for lg, info in all_leagues.items() if lg != "GLOBAL" and u_low in [parse_member_token(x)[0].lower() for x in (info.get("members") or "").split(",") if x.strip()]]
    joined = [(p.get("league_code") or "").strip().upper() for p in all_picks if p["username"].lower() == u_low and (p.get("league_code") or "GLOBAL").strip().upper() != "GLOBAL"]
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
        if f and (f.get("status") or "").strip().upper() == "FINISHED" and is_current_season(f.get("lock_time")):
            scored_cnt += 1
            pts, is_ex = calculate_fight_points(p, f)
            total_pts += pts
            if pts > 0:
                won_cnt += 1
                streak += 1
                best_streak = max(best_streak, streak)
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
            m_name, _ = parse_member_token(raw_m)
            if m_name:
                entry = players.setdefault(m_name.lower(), {"Nickname": m_name, "Leagues": set(), "Picks": 0})
                entry["Leagues"].add(lg_name)
    for p in all_picks:
        u_clean = p["username"].strip()
        entry = players.setdefault(u_clean.lower(), {"Nickname": u_clean, "Leagues": set(), "Picks": 0})
        entry["Picks"] += 1
        entry["Leagues"].add((p.get("league_code") or "GLOBAL").strip().upper())
    return [{"Nickname": v["Nickname"], "Status": ("✅ Picks In" if v["Picks"] > 0 else "⏳ 0 Picks (Account Only)"), "Picks Count": v["Picks"], "Predictors": ", ".join(sorted(v["Leagues"])) or "GLOBAL"} for v in sorted(players.values(), key=lambda x: (x["Picks"], x["Nickname"].lower()), reverse=True)]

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
            m_list = [x.strip() for x in (info.get("members") or "").split(",") if x.strip() and parse_member_token(x)[0].lower() != u_low]
            supabase.table("leagues").update({"members": ",".join(m_list)}).eq("league_name", lg_key).execute()
    clear_db_cache()
@st.cache_data(ttl=30, show_spinner=False)
def get_fights():
    return (supabase.table("fights").select("*").order("lock_time", desc=False).execute().data or []) if supabase else []

@st.cache_data(ttl=30, show_spinner=False)
def get_all_picks():
    return (supabase.table("picks").select("*").execute().data or []) if supabase else []

@st.cache_data(ttl=30, show_spinner=False)
def get_leagues():
    return {row["league_name"].upper(): row for row in (supabase.table("leagues").select("*").execute().data or [])} if supabase else {}

def clear_db_cache():
    get_fights.clear()
    get_all_picks.clear()
    get_leagues.clear()

@st.dialog("🥊 Fight Card Picks Locked In!")
def show_confirmation_modal(player, league, picks_list, fight_lookup, invite_code=""):
    label = "Main Pro Predictor" if league == "GLOBAL" else f"Local Predictor: {league}"
    st.success(f"Your predictions are saved for **{player}** ({label})!")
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
    if st.button("View My Locked-In Slip", type="primary", use_container_width=True, key="modal_close_btn"):
        st.rerun()
st.title("🥊 Free Boxing Fight Night Predictor")
st.write("**5 pts** Correct Winner • **+3 pts** Exact Method (KO/TKO or Decision) • **+5 pts** Exact KO Round • **15 pts** Draw!")
if not supabase:
    st.error("⚠️ Database not connected. Check 'SUPABASE_URL' and 'SUPABASE_KEY' in Streamlit Secrets.")
all_fights, all_picks, all_leagues = get_fights(), get_all_picks(), get_leagues()
fight_lookup = {f["id"]: f for f in all_fights}
is_admin_view = (st.query_params.get("admin") == "true") or bool(st.session_state.get("admin_mode_open"))
qp_league = str(st.query_params.get("league", "")).strip().upper()
qp_code = str(st.query_params.get("code", "")).strip().upper()
invited_league_obj = all_leagues[qp_league] if (qp_league and qp_league != "GLOBAL" and qp_league in all_leagues and qp_code == all_leagues[qp_league]["invite_code"].upper()) else None
is_logged_in = bool(st.session_state.get("profile_confirmed") and st.session_state.get("active_user"))
public_choice = st.query_params.get("view", "")

if not is_logged_in and not is_admin_view and public_choice != "leaderboard":
    if invited_league_obj:
        host_name = invited_league_obj.get("creator_username", "the Host")
        inv_prize = invited_league_obj.get("prize_note", "")
        prize_sub = f"<p style='margin:6px 0 0 0; color:#fbbf24;'>🏆 <strong>Group Prize:</strong> {inv_prize} <em>(Handled offline by host)</em></p>" if inv_prize else ""
        st.markdown(f"<div class='invite-hero'><h3 style='margin:0 0 6px 0; color:#4ade80;'>🎟️ You've Been Invited to: {qp_league}</h3><p style='margin:0; color:#e2e8f0;'>Hosted by <strong>{host_name}</strong> • Create a new account or log in below to enter</p>{prize_sub}</div>", unsafe_allow_html=True)
    auth_tab_new, auth_tab_login, auth_tab_help = st.tabs(["🆕 Create New Account", "🔓 Log In to Existing Account", "🔑 Forgot Nickname / Password"])
    with auth_tab_new:
        st.subheader("Create Your Free Player Account")
        new_mode_opts = ["🌍 Main Pro Fight Predictor", "🏠 Join a Local Predictor", "➕ Create Local Predictor"]
        new_mode = st.segmented_control("Where do you want to start?", new_mode_opts, default=(new_mode_opts[1] if invited_league_obj else new_mode_opts[0]), key="reg_mode_seg") or new_mode_opts[0]
        with st.form("create_new_account_form"):
            n1, n2, n3 = st.columns([1.6, 1.4, 1.5])
            reg_user = n1.text_input("Choose a Unique Nickname", placeholder="e.g. RingKing99").strip()
            reg_pw = n2.text_input("Create Password (6+ chars)", type="password", placeholder="Min 6 characters").strip()
            reg_rec = n3.text_input("Recovery Word (Optional)", placeholder="e.g. favourite boxer / pet").strip()
            reg_lg, reg_code, reg_prize = "GLOBAL", "", ""
            if new_mode.startswith("🏠"):
                rl1, rl2 = st.columns(2)
                reg_lg = rl1.text_input("Local Predictor Name", value=(qp_league if qp_league != "GLOBAL" else ""), placeholder="e.g. ESSEXBOXING").strip().upper()
                reg_code = rl2.text_input("Invite Password (Given by Host)", value=qp_code, placeholder="e.g. BOX-A1B2C3").strip().upper()
            elif new_mode.startswith("➕"):
                rc1, rc2 = st.columns(2)
                reg_lg = rc1.text_input("New Local Predictor Name", placeholder="e.g. REDLIONPUB or YORKHALL").strip().upper()
                reg_prize = rc2.text_input("🏆 Offline Prize Note (Optional)", placeholder="e.g. £20 Bar Tab • Handled offline by host").strip()
            reg_btn = st.form_submit_button("🥊 Create Account & Enter Fight Card", type="primary", use_container_width=True)
        if reg_btn:
            taken_name, _ = find_existing_nickname(reg_user, all_picks, all_leagues)
            packed_reg = pack_pin_and_recovery(reg_pw, reg_rec)
            if not is_clean_name(reg_user):
                st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
            elif taken_name:
                st.error(f"🔒 Nickname **{taken_name}** is already registered! Switch to the **🔓 Log In** tab if it's yours, or pick another nickname.")
            elif len(reg_pw) < 6:
                st.error("⚠️ Password must be at least **6 characters** long.")
            elif new_mode.startswith("🏠"):
                lg_obj = all_leagues.get(reg_lg)
                if not reg_lg or not lg_obj:
                    st.error(f"⚠️ Local Predictor **{reg_lg}** was not found.")
                elif reg_code != lg_obj["invite_code"].upper():
                    st.error(f"🔒 Incorrect Invite Password for **{reg_lg}**!")
                else:
                    record_league_member(reg_lg, reg_user, all_leagues, packed_reg)
                    send_admin_alert_email(f"🥊 New Account: {reg_user} ({reg_lg})", f"New player '{reg_user}' registered and joined '{reg_lg}'.")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = reg_user, reg_pw, reg_rec, reg_lg, lg_obj["invite_code"], True
                    st.rerun()
            elif new_mode.startswith("➕"):
                if not is_clean_name(reg_lg) or reg_lg == "GLOBAL":
                    st.error("⚠️ Local Predictor Name must be 3–20 clean characters (and cannot be 'GLOBAL').")
                elif reg_lg in all_leagues:
                    st.error(f"⚠️ The name **{reg_lg}** is already taken!")
                elif supabase:
                    new_c = generate_invite_code()
                    clean_p = reg_prize[:80] if (reg_prize and is_clean_text(reg_prize, max_len=80)) else ""
                    supabase.table("leagues").insert({"league_name": reg_lg, "invite_code": new_c, "creator_username": reg_user, "selected_fights": "", "prize_note": clean_p, "members": f"AUTH:{reg_user}:{packed_reg}"}).execute()
                    clear_db_cache()
                    send_admin_alert_email(f"🏠 New Account & League: {reg_lg} by {reg_user}", f"New player '{reg_user}' created Local Predictor '{reg_lg}' (Code: {new_c}).")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["just_created_league"], st.session_state["profile_confirmed"], st.session_state["next_page"] = reg_user, reg_pw, reg_rec, reg_lg, new_c, True, True, "📋 My Current Picks"
                    st.rerun()
            else:
                record_league_member("GLOBAL", reg_user, all_leagues, packed_reg)
                send_admin_alert_email(f"🥊 New Account: {reg_user} (Main Pro Predictor)", f"New player '{reg_user}' registered on Main Pro Fight Predictor.")
                st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = reg_user, reg_pw, reg_rec, "GLOBAL", "", True
                st.rerun()
    with auth_tab_login:
        st.subheader("Welcome Back — Log In to Your Account")
        with st.form("returning_player_login_form"):
            l_c1, l_c2 = st.columns(2)
            log_user = l_c1.text_input("Your Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
            log_pw = l_c2.text_input("Your Personal Password", type="password", placeholder="Enter your password").strip()
            log_btn = st.form_submit_button("🔓 Log In & View Fight Card", type="primary", use_container_width=True)
        if log_btn:
            canonical_u, saved_pw = find_existing_nickname(log_user, all_picks, all_leagues)
            if not canonical_u:
                st.error("⚠️ Nickname not found. Check spelling or use the **🆕 Create New Account** tab.")
            elif len(log_pw) < 6 or (saved_pw and not check_pw(log_pw, saved_pw)):
                st.error("🔒 Incorrect password for this nickname.")
            else:
                if invited_league_obj:
                    record_league_member(qp_league, canonical_u, all_leagues)
                final_lg = qp_league if invited_league_obj else "GLOBAL"
                final_inv = all_leagues.get(final_lg, {}).get("invite_code", "") if final_lg != "GLOBAL" else ""
                st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = canonical_u, log_pw, final_lg, final_inv, True
                st.rerun()
    with auth_tab_help:
        t_find, t_reset = st.tabs(["🔍 Find My Nickname", "🔄 Reset My Password"])
        with t_find:
            sq = st.text_input("Type part of your nickname (min 2 letters):", key="find_user_q").strip()
            if len(sq) >= 2:
                matches = [n for n in sorted({r["Nickname"] for r in get_all_registered_players(all_picks, all_leagues)}) if sq.lower() in n.lower()]
                if matches:
                    st.success("Matching nicknames: " + ", ".join(f"**{m}**" for m in matches[:15]))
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
                    canon_rst, auth_pin = find_existing_nickname(rst_user, all_picks, all_leagues)
                    cur_pin = u_rows[0].get("pin", "") if u_rows else (auth_pin or "")
                    if not canon_rst or not cur_pin:
                        st.error("⚠️ Nickname not found — email admin to reset.")
                    elif len(rst_new_pw) < 6:
                        st.error("⚠️ New password must be 6+ characters.")
                    elif not has_recovery_set(cur_pin):
                        st.error("🔒 No Recovery Word set. Email **freeboxingfightnightpredictor@gmail.com** to request a reset.")
                    elif not check_recovery_word(rst_proof, cur_pin):
                        st.error("🔒 Incorrect Recovery Word.")
                    elif supabase:
                        new_p = pack_pin_and_recovery(rst_new_pw, rst_new_rec) if rst_new_rec else f"{hash_pw(rst_new_pw)}|{unpack_pin_and_recovery(cur_pin)[1]}"
                        if u_rows:
                            supabase.table("picks").update({"pin": new_p}).eq("username", u_rows[0]["username"]).execute()
                        update_member_auth_tokens(canon_rst, new_p, all_leagues)
                        clear_db_cache()
                        st.success("✅ Password updated! Go to the **🔓 Log In** tab to sign in.")
    st.divider()
    g_c1, g_c2 = st.columns([3, 1])
    if g_c1.button("🏆 View Public Leaderboard Without Logging In", use_container_width=True, key="guest_lb_btn"):
        st.query_params["view"] = "leaderboard"
        st.session_state["current_page"] = "🏆 Leaderboard"
        st.rerun()
    if g_c2.button("🔐 Promoter Admin", use_container_width=True, key="front_admin_btn"):
        st.session_state["admin_mode_open"] = True
        st.session_state["current_page"] = "🔐 Promoter Admin"
        st.rerun()
    components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');if(!i.dataset.kb){i.dataset.kb='1';i.addEventListener('focus',()=>i.blur());}});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
    st.stop()

nav_options = ["🥊 Make Fight Picks", "📋 My Current Picks", "🏆 Leaderboard"] + (["🔐 Promoter Admin"] if is_admin_view else [])
if "next_page" in st.session_state:
    st.session_state["current_page"] = st.session_state.pop("next_page")
if is_admin_view and not is_logged_in and "current_page" not in st.session_state:
    st.session_state["current_page"] = "🔐 Promoter Admin"
if "current_page" not in st.session_state or st.session_state["current_page"] not in nav_options:
    st.session_state["current_page"] = "🔐 Promoter Admin" if is_admin_view else ("🏆 Leaderboard" if (public_choice == "leaderboard" and not is_logged_in) else "🥊 Make Fight Picks")
if not is_logged_in and (public_choice == "leaderboard" or is_admin_view):
    if st.button("← Back to Log In / Create Account", type="primary", key="back_to_auth_btn"):
        st.session_state["admin_mode_open"] = False
        st.query_params.clear()
        st.rerun()
selected_page = st.radio("Navigation", nav_options, key="current_page", horizontal=True, label_visibility="collapsed")
st.divider()
if selected_page == "🥊 Make Fight Picks":
    if not is_logged_in:
        st.query_params.clear()
        st.rerun()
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
        sw_codes = ["GLOBAL"] + user_lgs + ([league_code] if league_code not in (["GLOBAL"] + user_lgs) else [])
        sw_labels = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in sw_codes]
        cur_lbl = "🌍 Main Pro" if league_code == "GLOBAL" else f"🏠 {league_code}"
        picked_lbl = st.pills("🎯 Active Predictor (Tap to Switch):", sw_labels, default=cur_lbl, key="picks_top_lg_pills")
        if picked_lbl and picked_lbl != cur_lbl:
            new_lg = "GLOBAL" if picked_lbl == "🌍 Main Pro" else picked_lbl.replace("🏠 ", "").strip()
            st.session_state["active_league"] = new_lg
            st.session_state["active_invite"] = all_leagues.get(new_lg, {}).get("invite_code", "") if new_lg != "GLOBAL" else ""
            st.rerun()
    invite_code = all_leagues.get(league_code, {}).get("invite_code", "") if league_code != "GLOBAL" else ""
    league_info = all_leagues.get(league_code, {})
    bar_l, bar_r = st.columns([3.5, 1])
    if league_code == "GLOBAL":
        bar_l.info(f"🌍 **Main Pro Fight Predictor** | Player: **{username}**")
    else:
        bar_l.success(f"🏠 **Local Predictor: {league_code}** ({len(get_league_roster(league_code, all_leagues, all_picks))} players) | Player: **{username}**")
    if bar_r.button("🚪 Log Out", use_container_width=True, key="switch_pred_btn"):
        st.session_state["profile_confirmed"] = False
        st.rerun()
        for p, f in shown_pairs:
            with st.container(border=True):
                ci, cs = st.columns([3, 1.5])
                m_lbl = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
                r_lbl = f" Rd {p['pick_round']}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                ci.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}** — Pick: **{p['pick_winner']}{m_lbl}{r_lbl}**")
                if f["status"] == "CANCELLED":
                    cs.info("🚫 Cancelled / Void (0 pts)")
                elif f["status"] == "FINISHED":
                    pts_won = calculate_fight_points(p, f)[0]
                    cs.success(f"Finished (+{pts_won} pts)")
                elif is_locked(f["lock_time"]):
                    hrs_ago = (datetime.now(timezone.utc) - datetime.fromisoformat(str(f["lock_time"]).replace(" ", "T").replace("Z", "+00:00"))).total_seconds() / 3600
                    if hrs_ago >= 8:
                        cs.info("⏳ Awaiting Official Result")
                    else:
                        cs.warning("🔒 Locked (In Play)")
                else:
                    cs.info("🟢 Open to Edit")
elif selected_page == "🏆 Leaderboard":
    lh1, lh2 = st.columns([3, 1.1])
    lh1.subheader("Fight Night & Season Standings")
    if lh2.button("🔄 Refresh Standings", use_container_width=True, key="lb_refresh_btn"):
        clear_db_cache()
        st.rerun()
    cur_yr = datetime.now(ZoneInfo("Europe/London")).year
    cm1, cm2 = st.columns([1.5, 1.5])
    tf_opts = [f"🏆 {cur_yr} Season", "📅 Last 7 Days", "🌐 All-Time"]
    t_frame = cm2.segmented_control("Timeframe:", tf_opts, default=tf_opts[0], key="lb_tf_seg") or tf_opts[0]
    if is_logged_in:
        u_lgs = get_user_local_leagues(st.session_state["active_user"], all_picks, all_leagues)
        cur_act = st.session_state.get("active_league", "GLOBAL")
        saved_codes = ["GLOBAL"] + [lg for lg in u_lgs if lg != "GLOBAL"] + ([cur_act] if cur_act not in (["GLOBAL"] + u_lgs) else [])
        lb_opts = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in saved_codes] + ["🔍 Search Other"]
        def_lb = lb_opts[next((i for i, c in enumerate(saved_codes) if c == cur_act), 0)]
        picked_lb = cm1.pills("🎯 Tap Leaderboard:", lb_opts, default=def_lb, key="logged_in_lb_pills") or def_lb
        if picked_lb.startswith("🔍"):
            f_lg = cm1.text_input("Enter Local Predictor Name:", value=qp_league, placeholder="e.g. REDLIONPUB").strip().upper()
        else:
            f_lg = "GLOBAL" if picked_lb == "🌍 Main Pro" else picked_lb.replace("🏠 ", "").strip().upper()
    else:
        b_opts = ["🌍 Main Pro", "🏠 Local Predictor"]
        b_mode = cm1.segmented_control("Which Predictor?", b_opts, default=b_opts[0], key="guest_lb_seg") or b_opts[0]
        f_lg = cm1.text_input("Enter Local Predictor Name:", value=(qp_league if qp_league != "GLOBAL" else ""), placeholder="e.g. REDLIONPUB").strip().upper() if b_mode.startswith("🏠") else "GLOBAL"
    if f_lg and f_lg != "GLOBAL" and f_lg in all_leagues and all_leagues[f_lg].get("prize_note"):
        st.info(f"🏆 **{f_lg} Prize / Bragging Rights:** {all_leagues[f_lg]['prize_note']} *(Handled offline by host)*")
    crowd_pct = {}
    for fid in fight_lookup:
        fp = [p for p in all_picks if p["fight_id"] == fid]
        if fp:
            crowd_pct[fid] = {w: sum(1 for x in fp if x["pick_winner"] == w) / len(fp) for w in {x["pick_winner"] for x in fp}}
    roster_init = get_league_roster(f_lg, all_leagues, all_picks) if (f_lg and f_lg != "GLOBAL" and f_lg in all_leagues) else []
    board = {m: {"Player": m, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": False} for m in roster_init}
    breakdown_rows = []
    for p in all_picks:
        p_lg = (p.get("league_code") or "GLOBAL").strip().upper()
        f_obj = fight_lookup.get(p["fight_id"], {})
        is_global_pro = (f_obj.get("league_scope") or "GLOBAL").strip().upper() == "GLOBAL"
        if not f_lg or (p_lg != f_lg and not (f_lg == "GLOBAL" and is_global_pro)):
            continue
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": True})["_has"] = True
        if f_obj and (f_obj.get("status") or "").strip().upper() == "FINISHED":
            lk_s = str(f_obj.get("lock_time") or "").replace(" ", "T")
            if t_frame.startswith("🏆") and not is_current_season(lk_s):
                continue
            if t_frame.startswith("📅") and datetime.fromisoformat(lk_s.replace("Z", "+00:00")) < (datetime.now(timezone.utc) - timedelta(days=7)):
                continue
            pts, ex = calculate_fight_points(p, f_obj)
            board[ek]["Total Points"] += pts
            board[ek]["Exact Calls"] += (1 if ex else 0)
            board[ek]["Winners"] += (1 if pts > 0 else 0)
            breakdown_rows.append({"Player": ek, "Bout": f"{f_obj['fighter_a']} vs {f_obj['fighter_b']}", "Pick": f"{p['pick_winner']} ({p.get('pick_method', '')})", "Result": f"{f_obj.get('actual_winner')} ({f_obj.get('actual_method', '')})", "Pts": pts})
            if pts > 0:
                board[ek]["_streak"] += 1
                board[ek]["_best"] = max(board[ek]["_best"], board[ek]["_streak"])
                if crowd_pct.get(f_obj["id"], {}).get(p["pick_winner"], 1.0) < 0.25:
                    board[ek]["_upsets"] += 1
            else:
                board[ek]["_streak"] = 0
    if board:
        rows_out = []
        for v in board.values():
            badges = ([] if v["_has"] else ["⏳ Pending"]) + ([f"🔥 {v['_best']}x Streak"] if v["_best"] >= 3 else []) + (["🎯 Sniper"] if v["Exact Calls"] >= 2 else []) + (["💎 Underdog Hunter"] if v["_upsets"] >= 1 else [])
            rows_out.append({"Player": v["Player"], "Status / Badges": " • ".join(badges) or "✅ Picks In", "Winners": v["Winners"], "Exact Calls": v["Exact Calls"], "Total Points": v["Total Points"]})
        df = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
        scores_t = [tuple(df.loc[i, ["Total Points", "Exact Calls", "Winners"]]) for i in range(len(df))]
        ranks = []
        for i, sc in enumerate(scores_t):
            pos = scores_t.index(sc) + 1
            tied = scores_t.count(sc) > 1
            ranks.append(("👑 Joint #1" if tied else "👑 #1 Winner") if (pos == 1 and sc[0] > 0) else (f"T-#{pos}" if tied else f"#{pos}"))
        if df.loc[0, "Total Points"] > 0:
            p_cols = st.columns(min(3, len(df)))
            for idx, med in enumerate(["🥇 1st", "🥈 2nd", "🥉 3rd"][:len(p_cols)]):
                if df.loc[idx, "Total Points"] > 0:
                    p_cols[idx].metric(f"{med} ({ranks[idx]})", df.loc[idx, "Player"], f"{df.loc[idx, 'Total Points']} pts • {df.loc[idx, 'Exact Calls']} exact")
        df.insert(0, "Rank", ranks)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("⚖️ **Tie-Breaker Order:** 1. Total Points → 2. Exact Calls → 3. Correct Winners (still level = shared joint rank).")
        lb_title = "Main Pro Predictor" if f_lg == "GLOBAL" else f_lg
        top_lines = [f"🏆 {lb_title} Standings ({t_frame}):"] + [f"{df.loc[i, 'Rank']} {df.loc[i, 'Player']} — {df.loc[i, 'Total Points']} pts ({df.loc[i, 'Exact Calls']} exact)" for i in range(min(10, len(df)))]
        share_lb_url = build_local_invite_link(f_lg, all_leagues[f_lg]["invite_code"]) if (f_lg != "GLOBAL" and f_lg in all_leagues) else APP_SHARE_URL
        st.link_button("📲 Share Top 10 Standings on WhatsApp", build_whatsapp_url("\n".join(top_lines + ["", f"Play 100% Free 👉 {share_lb_url}"])), use_container_width=True)
        if breakdown_rows:
            with st.expander("📊 Points Breakdown by Finished Bout", expanded=False):
                st.dataframe(pd.DataFrame(breakdown_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No scored picks yet for this predictor/timeframe.")
elif selected_page == "🔐 Promoter Admin":
    st.subheader("Master Admin Control & Full Site Overview")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == ADMIN_PASSWORD and supabase:
        reg_players = get_all_registered_players(all_picks, all_leagues)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Fights", len(all_fights))
        m2.metric("Leagues", len([k for k in all_leagues if k != "GLOBAL"]))
        m3.metric("Accounts", len(reg_players))
        m4.metric("Picks", len(all_picks))
        uk_tz, today_uk = ZoneInfo("Europe/London"), datetime.now(ZoneInfo("Europe/London")).strftime("%Y-%m-%d")
        f_by_date = {}
        for f in all_fights:
            if not is_within_last_365_days(f.get("lock_time")):
                continue
            try:
                dt_u = datetime.fromisoformat(str(f["lock_time"]).replace(" ", "T").replace("Z", "+00:00")).astimezone(uk_tz)
                dk, dl = dt_u.strftime("%Y-%m-%d"), dt_u.strftime("%a %d %b")
            except Exception:
                dk = dl = (f.get("lock_time") or "TBC")[:10]
            f_by_date.setdefault(dk, {"label": dl, "fights": []})["fights"].append(f)
        adm_dkeys = sorted(f_by_date.keys())
        def_adk = today_uk if today_uk in f_by_date else (next((k for k in adm_dkeys if k >= today_uk), adm_dkeys[-1]) if adm_dkeys else "")
        past_ungraded = [f for f in all_fights if is_within_last_365_days(f.get("lock_time")) and (f.get("status") or "").upper() not in ["FINISHED", "CANCELLED"] and is_locked(f.get("lock_time"))]
        with st.expander(f"🏆 1. Grade Fight & Award Bonus Points ({len(past_ungraded)} Past Ungraded)", expanded=True):
            if all_fights:
                g_flt = st.segmented_control("Filter:", [f"⏳ Past Ungraded ({len(past_ungraded)})", "📅 By Date", f"📋 All ({len(all_fights)})"], default=(f"⏳ Past Ungraded ({len(past_ungraded)})" if past_ungraded else "📅 By Date"), key="adm_g_flt") or "📅 By Date"
                if g_flt.startswith("⏳") and past_ungraded:
                    pool = past_ungraded
                elif g_flt.startswith("📅") and adm_dkeys:
                    d_opts = [f"📅 {f_by_date[k]['label']} ({len(f_by_date[k]['fights'])})" for k in adm_dkeys]
                    d_map = {f"📅 {f_by_date[k]['label']} ({len(f_by_date[k]['fights'])})": k for k in adm_dkeys}
                    def_o = next((o for o in d_opts if d_map[o] == def_adk), d_opts[0])
                    sel_do = st.pills("Tap Fight Night Date:", d_opts, default=def_o, key="adm_grade_dpills") or def_o
                    pool = f_by_date[d_map[sel_do]]["fights"]
                else:
                    pool = all_fights
                b_opts = [f"{'✅' if f['status']=='FINISHED' else ('🚫' if f['status']=='CANCELLED' else '⏳')} {f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in pool]
                sel_b = st.pills("Tap Bout to Grade:", b_opts, default=b_opts[0], key="adm_grade_bpills") or b_opts[0]
                tf = next(f for f in pool if f["id"].startswith(sel_b.split("[")[-1].replace("]", "")))
                aw = st.segmented_control("Outcome:", [tf["fighter_a"], tf["fighter_b"], "Draw", "🚫 Cancelled / Void"], default=tf["fighter_a"], key="adm_aw") or tf["fighter_a"]
                if aw.startswith("🚫"):
                    if st.button("Mark Bout as Cancelled / Void (0 pts)", type="primary", use_container_width=True):
                        supabase.table("fights").update({"status": "CANCELLED", "actual_winner": "Cancelled", "actual_method": "Cancelled", "actual_round": None}).eq("id", tf["id"]).execute()
                        clear_db_cache()
                        st.rerun()
                else:
                    am = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO", key="adm_am") or "KO/TKO"
                    ar = st.pills("Round:", list(range(1, 13)), default=6, key="adm_ar") if am == "KO/TKO" else None
                    if st.button("Save Official Result & Bonus Points", type="primary", use_container_width=True):
                        supabase.table("fights").update({"status": "FINISHED", "actual_winner": aw, "actual_method": am, "actual_round": ar}).eq("id", tf["id"]).execute()
                        clear_db_cache()
                        st.rerun()
        with st.expander("➕ 2. Add Missing Pro Fight to Main Card", expanded=False):
            with st.form("adm_add_pro_fight_form"):
                a_ev = st.text_input("Event / TV Broadcaster", value="Pro Fight Night • 📺 DAZN UK")
                ac1, ac2 = st.columns(2)
                a_fa, a_fb = ac1.text_input("Fighter A (Red Corner)"), ac2.text_input("Fighter B (Blue Corner)")
                aw1, aw2 = st.columns(2)
                a_wt, a_ti = aw1.text_input("Weight Division (Optional)"), aw2.text_input("Title Belt(s) (Optional)")
                ad1, ad2 = st.columns(2)
                a_dt, a_tm = ad1.date_input("Fight Date"), ad2.time_input("Ringwalk Lock Time (UK)")
                if st.form_submit_button("➕ Publish Bout to Main Card", type="primary", use_container_width=True) and a_fa.strip() and a_fb.strip():
                    lock_iso = datetime.combine(a_dt, a_tm).replace(tzinfo=uk_tz).astimezone(timezone.utc).isoformat()
                    supabase.table("fights").insert({"id": f"pro-{uuid.uuid4().hex[:10]}", "event_name": a_ev.strip(), "fighter_a": a_fa.strip(), "fighter_b": a_fb.strip(), "weight_class": a_wt.strip(), "title_info": a_ti.strip(), "lock_time": lock_iso, "status": "OPEN", "league_scope": "GLOBAL"}).execute()
                    clear_db_cache()
                    st.success(f"Added **{a_fa} vs {a_fb}**!")
                    st.rerun()
        with st.expander("📺 3. Edit TV Broadcaster, Weight Division, Titles & Records", expanded=False):
            if adm_dkeys:
                ed_opts = [f"📅 {f_by_date[k]['label']}" for k in adm_dkeys]
                ed_map = {f"📅 {f_by_date[k]['label']}": k for k in adm_dkeys}
                def_eo = next((o for o in ed_opts if ed_map[o] == def_adk), ed_opts[0])
                sel_eo = st.pills("Tap Fight Night Date:", ed_opts, default=def_eo, key="adm_ed_dpills") or def_eo
                ed_dk = ed_map[sel_eo]
                s_tv = st.pills("Tap TV Broadcaster for Whole Card:", ["DAZN UK", "TNT Sports", "Sky Sports", "Amazon Prime Video UK", "Netflix"], default="DAZN UK", key="adm_tv_pills") or "DAZN UK"
                if st.button(f"Apply 📺 {s_tv} to All Bouts on {f_by_date[ed_dk]['label']}", type="primary", use_container_width=True):
                    for f in f_by_date[ed_dk]["fights"]:
                        supabase.table("fights").update({"event_name": f"Pro Fight Night • 📺 {s_tv}"}).eq("id", f["id"]).execute()
                    clear_db_cache()
                    st.rerun()
                eb_opts = [f"{f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in f_by_date[ed_dk]["fights"]]
                sel_eb = st.pills("Or Tap Single Bout to Edit Details:", eb_opts, default=eb_opts[0], key="adm_ed_bpills") or eb_opts[0]
                rf = next(f for f in f_by_date[ed_dk]["fights"] if f["id"].startswith(sel_eb.split("[")[-1].replace("]", "")))
                nev, nwt, nti = st.text_input("Event / TV", value=rf.get("event_name") or ""), st.text_input("Weight Division", value=rf.get("weight_class") or ""), st.text_input("Title Belt(s)", value=rf.get("title_info") or "")
                rc1, rc2 = st.columns(2)
                nra, nrb = rc1.text_input(f"{rf['fighter_a']} Record", value=rf.get("record_a") or ""), rc2.text_input(f"{rf['fighter_b']} Record", value=rf.get("record_b") or "")
                if st.button("Save Bout Details", use_container_width=True):
                    supabase.table("fights").update({"event_name": nev.strip(), "weight_class": nwt.strip(), "title_info": nti.strip(), "record_a": nra.strip(), "record_b": nrb.strip()}).eq("id", rf["id"]).execute()
                    clear_db_cache()
                    st.rerun()
        with st.expander(f"👥 4. Registered Players ({len(reg_players)}) & Password Reset", expanded=False):
            if reg_players:
                df_reg = pd.DataFrame(reg_players)
                st.dataframe(df_reg, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Players CSV", df_reg.to_csv(index=False).encode("utf-8"), "registered-players.csv", "text/csv", key="exp_reg_csv", use_container_width=True)
                sel_u = st.pills("Tap Player Account:", [r["Nickname"] for r in reg_players], default=reg_players[0]["Nickname"], key="adm_u_pills") or reg_players[0]["Nickname"]
                u_act = st.segmented_control("Action:", ["🔑 Reset Password", "🗑️ Delete Account Completely"], default="🔑 Reset Password", key="adm_u_act") or "🔑 Reset Password"
                if u_act.startswith("🔑"):
                    ap = st.text_input("New Temporary Password (6+ chars)", key="adm_rst_p").strip()
                    if st.button(f"Update Password for {sel_u}", type="primary", use_container_width=True) and len(ap) >= 6:
                        supabase.table("picks").update({"pin": hash_pw(ap)}).eq("username", sel_u).execute()
                        clear_db_cache()
                        st.success("Password reset!")
                        st.rerun()
                elif st.button(f"🗑️ Permanently Delete {sel_u}", type="primary", use_container_width=True):
                    delete_player_completely(sel_u, all_leagues)
                    st.rerun()

        with st.expander(f"🗑️ 5. Manage / Delete Fights ({len(all_fights)}) & Local Leagues ({len([k for k in all_leagues if k != 'GLOBAL'])})", expanded=False):
            m_tab = st.segmented_control("Manage:", ["🥊 Fights", "🏠 Local Leagues", "📋 Individual Picks", "🔄 Reset Season"], default="🥊 Fights", key="adm_m_seg") or "🥊 Fights"
            if m_tab.startswith("🥊") and adm_dkeys:
                df_f = pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "league_scope", "status", "lock_time"]]
                st.download_button("📥 Export Fights CSV", df_f.to_csv(index=False).encode("utf-8"), "fights-export.csv", "text/csv", key="exp_f_csv", use_container_width=True)
                dd_opts = [f"📅 {f_by_date[k]['label']}" for k in adm_dkeys]
                dd_map = {f"📅 {f_by_date[k]['label']}": k for k in adm_dkeys}
                sel_dd = st.pills("Tap Date:", dd_opts, default=next((o for o in dd_opts if dd_map[o] == def_adk), dd_opts[0]), key="adm_del_dpills") or dd_opts[0]
                db_opts = [f"{f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in f_by_date[dd_map[sel_dd]]["fights"]]
                sel_db = st.pills("Tap Bout to Delete:", db_opts, default=db_opts[0], key="adm_del_bpills") or db_opts[0]
                df_obj = next(f for f in f_by_date[dd_map[sel_dd]]["fights"] if f["id"].startswith(sel_db.split("[")[-1].replace("]", "")))
                if st.button(f"🗑️ Delete {df_obj['fighter_a']} vs {df_obj['fighter_b']}", type="primary", use_container_width=True):
                    supabase.table("picks").delete().eq("fight_id", df_obj["id"]).execute()
                    supabase.table("fights").delete().eq("id", df_obj["id"]).execute()
                    clear_db_cache()
                    st.rerun()
            elif m_tab.startswith("🏠"):
                lkeys = sorted([k for k in all_leagues.keys() if k != "GLOBAL"])
                if lkeys:
                    st.dataframe(pd.DataFrame([all_leagues[k] for k in lkeys]), use_container_width=True, hide_index=True)
                    dl_lg = st.pills("Tap League to Delete:", lkeys, default=lkeys[0], key="adm_del_lg_pills") or lkeys[0]
                    if st.button(f"🗑️ Delete League {dl_lg}", type="primary", use_container_width=True):
                        supabase.table("picks").delete().eq("league_code", dl_lg).execute()
                        supabase.table("fights").delete().eq("league_scope", dl_lg).execute()
                        supabase.table("leagues").delete().eq("league_name", dl_lg).execute()
                        clear_db_cache()
                        st.rerun()
            elif m_tab.startswith("📋") and all_picks:
                f_names = {f["id"]: f"{f['fighter_a']} vs {f['fighter_b']}" for f in all_fights}
                df_p = pd.DataFrame([{"Player": p["username"], "Predictor": p.get("league_code", "GLOBAL"), "Bout": f_names.get(p["fight_id"], p["fight_id"]), "Pick": p["pick_winner"], "Method": p.get("pick_method", ""), "Round": p.get("pick_round")} for p in all_picks])
                st.dataframe(df_p, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Picks CSV", df_p.to_csv(index=False).encode("utf-8"), "picks-export.csv", "text/csv", key="exp_p_csv", use_container_width=True)
                pu_opts = sorted(list({p["username"] for p in all_picks}))
                sel_pu = st.pills("Filter Picks by Player:", pu_opts, default=pu_opts[0], key="adm_pu_pills") or pu_opts[0]
                u_p_list = [p for p in all_picks if p["username"] == sel_pu]
                up_labels = [f"[{p.get('league_code', 'GLOBAL')}] {f_names.get(p['fight_id'], p['fight_id'])} ({p['pick_winner']}) [{p['fight_id'][:6]}]" for p in u_p_list]
                sel_up = st.pills("Tap Pick to Delete:", up_labels, default=up_labels[0], key="adm_up_pills") or up_labels[0]
                if st.button("🗑️ Delete Selected Pick", type="primary", use_container_width=True):
                    tp = next(p for p in u_p_list if p["fight_id"].startswith(sel_up.split("[")[-1].replace("]", "")) and sel_up.startswith(f"[{p.get('league_code', 'GLOBAL')}]"))
                    supabase.table("picks").delete().eq("username", tp["username"]).eq("fight_id", tp["fight_id"]).eq("league_code", tp.get("league_code", "GLOBAL")).execute()
                    clear_db_cache()
                    st.rerun()
            elif m_tab.startswith("🔄"):
                if st.checkbox("Yes, clear all player picks and reset points to 0", key="confirm_lb_reset") and st.button("Reset Leaderboard Now", type="primary", use_container_width=True):
                    supabase.table("picks").delete().neq("username", "").execute()
                    clear_db_cache()
                    st.rerun()

components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');if(!i.dataset.kb){i.dataset.kb='1';i.addEventListener('focus',()=>i.blur());}});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
if TIP_JAR_URL:
    st.divider()
    tc1, tc2 = st.columns([3, 1.2])
    tc1.markdown("🥊 **Enjoying the Free Boxing Predictor?** Help keep the servers & live odds running every fight night!")
    tc2.link_button("🩹 Tip the Cutman", TIP_JAR_URL, use_container_width=True)
st.divider()
st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org")
st.markdown("📩 **Questions, Sponsorships or Password Help?** Email us at [freeboxingfightnightpredictor@gmail.com](mailto:freeboxingfightnightpredictor@gmail.com)")
