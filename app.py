import streamlit as st
import streamlit.components.v1 as components
import os, re, io, uuid, time, random, string, hashlib, urllib.parse, smtplib, base64
from email.mime.text import MIMEText
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import qrcode
from PIL import Image, ImageDraw
from supabase import create_client, Client

st.set_page_config(page_title="Ringside Club • Boxing Fight Night Predictor", page_icon="logo.png" if os.path.exists("logo.png") else "🥊", layout="wide")
st.markdown("""<style>
header[data-testid="stHeader"], div[data-testid="stToolbar"], #MainMenu, .viewerBadge_container__r5tak, footer { display: none !important; }
html, body, .stApp {

header[data-testid="stHeader"], div[data-testid="stToolbar"], #MainMenu, .viewerBadge_container__r5tak, footer { display: none !important; }

html, body, .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background: radial-gradient(circle at 50% 0%, #121622 0%, #06070a 68%);
    color: #f4f4f6;
}
.block-container { padding-top: 0.75rem; padding-bottom: 2.5rem; max-width: 1080px; }

div[data-testid="stRadio"] > div {
    background: #0b0e14; padding: 6px; border-radius: 14px;
    border: 1px solid rgba(212, 175, 55, 0.28); gap: 6px; flex-wrap: wrap;
}
div[data-testid="stRadio"] label {
    background: #121621; border-radius: 10px; padding: 10px 16px !important; min-height: 44px;
    border: 1px solid #1f2536; cursor: pointer; font-weight: 600; color: #d1d5db;
    display: inline-flex; align-items: center; justify-content: center; letter-spacing: 0.3px;
}
div[data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(135deg, #7f1d1d, #991b1b) !important;
    color: #ffffff !important; border-color: #d4af37 !important;
    box-shadow: 0 4px 16px rgba(212, 175, 55, 0.2);
}
div[data-testid="stRadio"] label[data-testid="stWidgetLabel"] { display: none !important; }
div[data-testid="stButton"] button[kind="primary"], div[data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #881337 0%, #7f1d1d 100%) !important;
    color: #ffffff !important; border: 1px solid #d4af37 !important;
    font-weight: 700 !important; border-radius: 12px !important; min-height: 46px !important;
    letter-spacing: 0.4px; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45);
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: #111520 !important; color: #e5e7eb !important;
    border: 1px solid #262d40 !important; border-radius: 10px !important; min-height: 42px !important;
}

.hero-banner {
    display: flex; align-items: center; gap: 14px; flex-wrap: nowrap;
    background: linear-gradient(135deg, #090b10 0%, #111521 58%, #230a12 100%);
    border: 1px solid rgba(212, 175, 55, 0.55); border-radius: 16px;
    padding: 10px 16px; margin-bottom: 10px; box-shadow: 0 10px 28px rgba(0, 0, 0, 0.65);
}
.hero-logo { width: 58px; height: 58px; object-fit: contain; flex-shrink: 0; filter: drop-shadow(0 4px 10px rgba(0,0,0,0.8)); }
.hero-text { flex: 1; min-width: 0; }
.hero-banner h1 {
    font-family: 'Cinzel', Georgia, serif; margin: 0 0 2px 0;
    font-size: 1.24rem; line-height: 1.15; color: #ffffff; letter-spacing: 1.4px; font-weight: 700;
}
.hero-banner h1 span { color: #e5c158; font-weight: 600; }
.hero-banner p { margin: 0; color: #9ca3af; font-size: 0.80rem; line-height: 1.35; }
.hero-badge {
    display: inline-block; background: rgba(212, 175, 55, 0.09);
    border: 1px solid rgba(212, 175, 55, 0.45); color: #f3d98b;
    padding: 2px 9px; border-radius: 999px; font-size: 0.68rem; font-weight: 600;
    margin-top: 5px; margin-right: 5px; letter-spacing: 0.4px;
}
.hero-badge-red {
    display: inline-block; background: #7f1d1d; border: 1px solid #d4af37;
    color: #ffffff; padding: 2px 9px; border-radius: 999px; font-size: 0.68rem;
    font-weight: 700; margin-top: 5px; margin-right: 5px; letter-spacing: 0.4px;
}

@media (max-width: 640px) {
    .block-container { padding-top: 0.4rem !important; padding-left: 0.7rem !important; padding-right: 0.7rem !important; }
    .hero-banner { padding: 8px 11px; gap: 10px; margin-bottom: 8px; border-radius: 12px; }
    .hero-logo { width: 42px; height: 42px; }
    .hero-banner h1 { font-size: 0.96rem; letter-spacing: 0.9px; }
    .hero-banner p { font-size: 0.71rem; }
    .hero-badge { display: none !important; }
    .hero-badge-red { font-size: 0.62rem; padding: 1px 7px; margin-top: 3px; }
}
.invite-hero {
    background: linear-gradient(135deg, #0b111c 0%, #121726 65%, #21190c 100%);
    border: 1px solid #d4af37; border-radius: 14px; padding: 14px 18px; margin-bottom: 12px;
}
.sponsor-card {
    display: flex; align-items: center; gap: 12px;
    background: linear-gradient(90deg, #0d1017 0%, #1a160c 100%);
    border: 1px solid rgba(212, 175, 55, 0.55); border-left: 4px solid #d4af37;
    border-radius: 12px; padding: 9px 14px; margin: 6px 0 10px 0;
}
.hof-strip {
    background: linear-gradient(90deg, #1b1508 0%, #2b1f09 50%, #1b1508 100%);
    border: 1px solid #d4af37; border-radius: 12px; padding: 9px 14px; margin: 6px 0 10px 0;
    font-size: 13px; color: #f3d98b;
}
.venue-showcase {
    background: linear-gradient(135deg, #0c1018 0%, #141927 65%, #21170b 100%);
    border: 1px solid rgba(212, 175, 55, 0.55); border-radius: 14px;
    padding: 13px 16px; margin: 10px 0 8px 0;
}
.odds-strip {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;
    background: #0b0e16; border: 1px solid #1e2436; border-radius: 10px;
    padding: 7px 11px; margin: 6px 0 8px 0; font-size: 12px; color: #d1d5db;
}
.badge-pill { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; margin-bottom: 4px; letter-spacing: 0.2px; }
div[data-baseweb="select"] input, [role="combobox"] { caret-color: transparent !important; }
</style>
""", unsafe_allow_html=True)
DEFAULT_APP_HOST = ".".join(["uk-boxing-predictor", "streamlit", "app"])
DEFAULT_APP_URL = urllib.parse.urlunparse(("https", DEFAULT_APP_HOST, "", "", "", ""))
SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", ""))
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", ""))
ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD", os.environ.get("ADMIN_PASSWORD", "Promoter2026"))
APP_SHARE_URL = st.secrets.get("APP_SHARE_URL", os.environ.get("APP_SHARE_URL", DEFAULT_APP_URL)).strip().rstrip("/")
if APP_SHARE_URL in ["https://streamlit.app", "http://streamlit.app", ""]:
    APP_SHARE_URL = DEFAULT_APP_URL
TIP_JAR_URL = st.secrets.get("TIP_JAR_URL", st.secrets.get("TIP_URL", st.secrets.get("STRIPE_TIP_URL", st.secrets.get("KOFI_URL", os.environ.get("TIP_JAR_URL", "")))))
AFFILIATE_URL = st.secrets.get("AFFILIATE_URL", os.environ.get("AFFILIATE_URL", ""))
AFFILIATE_TEXT = st.secrets.get("AFFILIATE_TEXT", os.environ.get("AFFILIATE_TEXT", "🔥 Fight Night Free Bets & Boosted Boxing Odds (18+ T&Cs Apply)"))
AMAZON_GEAR_URL = st.secrets.get("AMAZON_GEAR_URL", st.secrets.get("AMAZON_URL", st.secrets.get("AMAZON_AFFILIATE_URL", st.secrets.get("AMAZON_LINK", os.environ.get("AMAZON_GEAR_URL", "")))))
AMAZON_GEAR_TEXT = st.secrets.get("AMAZON_GEAR_TEXT", os.environ.get("AMAZON_GEAR_TEXT", "🥊 Shop Official Boxing Gloves, Heavy Bags & Training Gear on Amazon"))
NOTIFY_EMAIL = st.secrets.get("NOTIFY_EMAIL", os.environ.get("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com"))
GMAIL_APP_PASSWORD = st.secrets.get("GMAIL_APP_PASSWORD", os.environ.get("GMAIL_APP_PASSWORD", ""))

@st.cache_resource
def init_supabase() -> Client | None:
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            return create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception:
            return None
    return None

supabase = init_supabase()
@st.cache_data(show_spinner=False)
def get_default_brand_logo_b64():
    if os.path.exists("logo.png"):
        try:
            with open("logo.png", "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except Exception:
            pass
    S = 2
    W, H = 512 * S, 512 * S
    cx, cy = W // 2, H // 2
    y_idx, x_idx = np.ogrid[:H, :W]

    sheen = 0.65 + 0.35 * np.sin(((x_idx * 0.65 + y_idx * 1.15) / float(W + H)) * np.pi * 2.8)
    gold_arr = np.zeros((H, W, 4), dtype=np.uint8)
    gold_arr[..., 0] = np.clip(192 + 63 * sheen, 0, 255)
    gold_arr[..., 1] = np.clip(156 + 68 * sheen, 0, 255)
    gold_arr[..., 2] = np.clip(68 + 55 * sheen, 0, 255)
    gold_arr[..., 3] = 255
    gold_tex = Image.fromarray(gold_arr, "RGBA")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    gold_mask = Image.new("L", (W, H), 0)
    gm = ImageDraw.Draw(gold_mask)

    draw.ellipse([18 * S, 18 * S, W - 18 * S, H - 18 * S], fill="#06070a")
    draw.ellipse([36 * S, 36 * S, W - 36 * S, H - 36 * S], fill="#0d1017")
    gm.ellipse([18 * S, 18 * S, W - 18 * S, H - 18 * S], outline=255, width=7 * S)
    gm.ellipse([35 * S, 35 * S, W - 35 * S, H - 35 * S], outline=255, width=2 * S)
    dist_sq = ((x_idx - cx) / (125.0 * S)) ** 2 + ((y_idx - 148 * S) / (105.0 * S)) ** 2
    glow_alpha = np.clip((1.0 - dist_sq) * 70, 0, 70).astype(np.uint8)
    glow_layer = Image.new("RGBA", (W, H), (136, 19, 55, 0))
    glow_layer.putalpha(Image.fromarray(glow_alpha, "L"))
    canvas = Image.alpha_composite(canvas, glow_layer)
    draw = ImageDraw.Draw(canvas)

    gx, gy = cx + 8 * S, 138 * S
    draw.rounded_rectangle([gx - 48 * S, gy - 44 * S, gx + 48 * S, gy + 32 * S], radius=32 * S, fill="#7f1d1d")
    draw.rounded_rectangle([gx - 36 * S, gy - 36 * S, gx + 32 * S, gy - 6 * S], radius=18 * S, fill="#9f1239")
    gm.rounded_rectangle([gx - 48 * S, gy - 44 * S, gx + 48 * S, gy + 32 * S], radius=32 * S, outline=255, width=3 * S)
    draw.rounded_rectangle([gx - 66 * S, gy - 10 * S, gx - 26 * S, gy + 30 * S], radius=15 * S, fill="#881337")
    gm.rounded_rectangle([gx - 66 * S, gy - 10 * S, gx - 26 * S, gy + 30 * S], radius=15 * S, outline=255, width=3 * S)
    draw.rounded_rectangle([gx - 38 * S, gy + 30 * S, gx + 38 * S, gy + 58 * S], radius=8 * S, fill="#06070a")
    gm.rounded_rectangle([gx - 38 * S, gy + 30 * S, gx + 38 * S, gy + 58 * S], radius=8 * S, outline=255, width=3 * S)
    gm.line([(gx - 22 * S, gy + 44 * S), (gx + 22 * S, gy + 44 * S)], fill=255, width=2 * S)

    gm.line([(92 * S, 224 * S), (W - 92 * S, 224 * S)], fill=255, width=2 * S)
    draw.text((cx, 280 * S), "RINGSIDE", fill="#f8fafc", anchor="mm", font_size=66 * S)
    gm.text((cx, 342 * S), "P R E D I C T O R", fill=255, anchor="mm", font_size=26 * S)
    gm.line([(130 * S, 376 * S), (W - 130 * S, 376 * S)], fill=255, width=2 * S)

    draw.rounded_rectangle([184 * S, 396 * S, W - 184 * S, 428 * S], radius=16 * S, fill="#7f1d1d")
    gm.rounded_rectangle([184 * S, 396 * S, W - 184 * S, 428 * S], radius=16 * S, outline=255, width=2 * S)
    draw.text((cx, 412 * S), "100% FREE", fill="#ffffff", anchor="mm", font_size=16 * S)

    canvas = Image.composite(gold_tex, canvas, gold_mask).resize((256, 256), Image.Resampling.LANCZOS)
    buf = io.BytesIO(); canvas.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")
def send_admin_alert_email(subject, body_text):
    if not NOTIFY_EMAIL or not GMAIL_APP_PASSWORD:
        return False, "Missing NOTIFY_EMAIL or GMAIL_APP_PASSWORD in Streamlit Secrets."
    smtp_host = ".".join(["smtp", "gmail", "com"])
    try:
        msg = MIMEText(body_text, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = NOTIFY_EMAIL
        msg["To"] = NOTIFY_EMAIL
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=8) as srv:
            srv.login(NOTIFY_EMAIL, GMAIL_APP_PASSWORD.replace(" ", ""))
            srv.send_message(msg)
        return True, "Test email sent!"
    except Exception as e:
        return False, str(e)

def send_user_confirmation_email(to_email, org_name, league_name):
    if not NOTIFY_EMAIL or not GMAIL_APP_PASSWORD or not to_email:
        return False
    smtp_host = ".".join(["smtp", "gmail", "com"])
    try:
        body = (
            f"Hi {org_name},\n\n"
            f"Thanks for requesting your free custom Fight Night Predictor for {league_name}.\n\n"
            f"We're setting up your custom fight card, printable A4 QR poster, and Host Access login now. "
            f"We will reply directly to this email thread as soon as it's ready!\n\n"
            f"Best regards,\n"
            f"Ringside Boxing Predictor"
        )
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = f"Request Received: {league_name} Fight Night Predictor"
        msg["From"] = f"Ringside Boxing Predictor <{NOTIFY_EMAIL}>"
        msg["To"] = to_email.strip()
        msg["Reply-To"] = NOTIFY_EMAIL
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=8) as srv:
            srv.login(NOTIFY_EMAIL, GMAIL_APP_PASSWORD.replace(" ", ""))
            srv.send_message(msg)
        return True
    except Exception:
        return False

def render_affiliate_banner():
    if AFFILIATE_URL:
        st.markdown(f"<div style='background:linear-gradient(90deg,#0d1017,#1a1714);border:1px solid #d4af37;border-radius:10px;padding:10px 14px;margin:10px 0;text-align:center;'><a href='{AFFILIATE_URL}' target='_blank' rel='nofollow sponsored noopener' style='color:#f3d98b;font-weight:700;text-decoration:none;'>{AFFILIATE_TEXT} 👉</a><div style='font-size:11px;color:#94a3b8;margin-top:3px;'>Ad / Partner Link • 18+ Please Gamble Responsibly (GambleAware.org)</div></div>", unsafe_allow_html=True)

def render_amazon_banner():
    if AMAZON_GEAR_URL:
        st.markdown(f"<div style='background:linear-gradient(90deg,#11141d,#211910);border:1px solid #b48a28;border-radius:10px;padding:10px 14px;margin:8px 0;text-align:center;'><a href='{AMAZON_GEAR_URL}' target='_blank' rel='nofollow sponsored noopener' style='color:#fde68a;font-weight:700;text-decoration:none;'>{AMAZON_GEAR_TEXT} 👉</a><div style='font-size:11px;color:#cbd5e1;margin-top:4px;'>Ad • As an Amazon Associate I earn from qualifying purchases.</div></div>", unsafe_allow_html=True)

def render_tip_and_footer():
    render_amazon_banner()
    if TIP_JAR_URL:
        st.divider()
        tc1, tc2 = st.columns([3, 1.2])
        tc1.markdown("🥊 **Enjoying the Free Ringside Predictor?** Help keep the servers & live odds running every fight night!")
        tc2.link_button("🎤 Tip the Promoter", TIP_JAR_URL, use_container_width=True)
    st.divider()
    st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org • As an Amazon Associate I earn from qualifying purchases.")
    st.markdown("📩 **Questions, Club/Pub Partnerships or Password Help?** Email us at [freeboxingfightnightpredictor@gmail.com](mailto:freeboxingfightnightpredictor@gmail.com)")
def hash_pw(raw_pw):
    return hashlib.sha256(f"box_salt_2026_{raw_pw.strip()}".encode("utf-8")).hexdigest()[:24]

def pack_pin_and_recovery(raw_pw, raw_rec=""):
    pw_h = hash_pw(raw_pw)
    rec_clean = raw_rec.strip().lower()
    if rec_clean:
        rec_h = hashlib.sha256(f"box_rec_2026_{rec_clean}".encode("utf-8")).hexdigest()[:16]
        return f"{pw_h}|{rec_h}"
    return pw_h

def unpack_pin_and_recovery(stored_val):
    s = str(stored_val or "").strip()
    if "|" in s:
        p1, p2 = s.split("|", 1)
        return p1, p2
    return s, ""

def has_recovery_set(stored_val):
    candidates = stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]
    return any(bool(unpack_pin_and_recovery(c)[1]) for c in candidates if c)

def check_recovery_word(raw_rec, stored_val):
    if not raw_rec.strip():
        return False
    candidates = stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]
    cand_h = hashlib.sha256(f"box_rec_2026_{raw_rec.strip().lower()}".encode("utf-8")).hexdigest()[:16]
    for c in candidates:
        _, saved_rec_h = unpack_pin_and_recovery(c)
        if saved_rec_h and cand_h == saved_rec_h:
            return True
    return False

def check_pw(raw_pw, stored_val):
    if not stored_val:
        return True
    candidates = [c for c in (stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]) if str(c or "").strip()]
    if not candidates:
        return True
    clean_in = raw_pw.strip()
    h_cur = hash_pw(clean_in)
    h_full = hashlib.sha256(f"box_salt_2026_{clean_in}".encode("utf-8")).hexdigest()
    h_unsalted = hashlib.sha256(clean_in.encode("utf-8")).hexdigest()
    for item in candidates:
        saved_pw_h, _ = unpack_pin_and_recovery(item)
        if saved_pw_h and saved_pw_h in (h_cur, h_full, h_unsalted, h_unsalted[:24], clean_in):
            return True
    return False

def generate_invite_code():
    return "BOX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

BAD_WORDS = {"fuck", "shit", "cunt", "bitch", "nigger", "faggot", "slut", "whore", "dick", "cock", "pussy", "wanker", "twat", "prick", "bastard"}

def is_clean_name(val, min_len=3, max_len=20):
    s = (val or "").strip()
    if not (min_len <= len(s) <= max_len) or not re.match(r"^[A-Za-z0-9 _-]+$", s):
        return False
    low = re.sub(r"[^a-z]", "", s.lower())
    return not any(bw in low for bw in BAD_WORDS)

def is_clean_text(val, max_len=140):
    s = (val or "").strip()
    if not s or len(s) > max_len:
        return False
    low = re.sub(r"[^a-z]", "", s.lower())
    return not any(bw in low for bw in BAD_WORDS)
def find_existing_nickname(nickname, all_picks, all_leagues):
    target = (nickname or "").strip().lower()
    if not target:
        return None, None
    canonical = None
    pins = []
    for p in all_picks:
        u = (p.get("username") or "").strip()
        if u.lower() == target:
            canonical = canonical or u
            if p.get("pin") and p["pin"] not in pins:
                pins.append(p["pin"])
    for lg in all_leagues.values():
        if (lg.get("invite_code") or "") == "CHAT-WALL":
            continue
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            if ms.startswith("AUTH:"):
                parts = ms.split(":", 2)
                if len(parts) == 3 and parts[1].strip().lower() == target:
                    canonical = canonical or parts[1].strip()
                    if parts[2] and parts[2] not in pins:
                        pins.append(parts[2])
            elif ms and not ms.startswith("BANNED:") and ms.lower() == target:
                canonical = canonical or ms
    if canonical:
        return canonical, pins
    return None, None

def update_user_credentials_everywhere(username, packed_pin, all_leagues):
    if not supabase or not username or not packed_pin:
        return
    u_clean = username.strip()
    u_low = u_clean.lower()
    try:
        supabase.table("picks").update({"pin": packed_pin}).ilike("username", u_clean).execute()
    except Exception:
        pass
    for lg_code, lg in all_leagues.items():
        if (lg.get("invite_code") or "") in ["REQ-PENDING", "CHAT-WALL"]:
            continue
        cur_m = [x.strip() for x in (lg.get("members") or "").split(",") if x.strip()]
        changed = False
        new_m = []
        for m in cur_m:
            if m.lower() == u_low or m.lower().startswith(f"auth:{u_low}:"):
                new_m.append(f"AUTH:{u_clean}:{packed_pin}")
                changed = True
            else:
                new_m.append(m)
        if changed:
            try:
                supabase.table("leagues").update({"members": ",".join(new_m)}).eq("league_name", lg_code).execute()
            except Exception:
                pass
    clear_db_cache()

def get_all_registered_players(all_picks, all_leagues):
    players = {}
    for p in all_picks:
        u = (p.get("username") or "").strip()
        if not u: continue
        k = u.lower()
        players.setdefault(k, {"Nickname": u, "Picks": 0, "Predictors": set(), "Recovery Set": "No"})
        players[k]["Picks"] += 1
        players[k]["Predictors"].add((p.get("league_code") or "GLOBAL").strip().upper())
        if has_recovery_set(p.get("pin", "")):
            players[k]["Recovery Set"] = "Yes ✅"
    for lg_code, lg in all_leagues.items():
        if lg_code == "GLOBAL" or (lg.get("invite_code") or "") in ["REQ-PENDING", "CHAT-WALL"]: continue
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            if ms.startswith("AUTH:"):
                parts = ms.split(":", 2)
                if len(parts) == 3:
                    u = parts[1].strip()
                    players.setdefault(u.lower(), {"Nickname": u, "Picks": 0, "Predictors": set(), "Recovery Set": "Yes ✅" if has_recovery_set(parts[2]) else "No"})["Predictors"].add(lg_code)
            elif ms and not ms.startswith("BANNED:"):
                players.setdefault(m.lower(), {"Nickname": ms, "Picks": 0, "Predictors": set(), "Recovery Set": "No"})["Predictors"].add(lg_code)
    return [{"Nickname": v["Nickname"], "Picks": v["Picks"], "Predictors": ", ".join(sorted(v["Predictors"])) or "GLOBAL", "Recovery Set": v["Recovery Set"]} for v in sorted(players.values(), key=lambda x: x["Nickname"].lower())]

def delete_player_completely(target_user, all_leagues):
    if not supabase or not target_user: return
    t_low = target_user.strip().lower()
    supabase.table("picks").delete().ilike("username", target_user.strip()).execute()
    for lg_code, lg in all_leagues.items():
        if lg_code == "GLOBAL" or (lg.get("invite_code") or "") == "CHAT-WALL": continue
        kept = []
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            if not ms: continue
            name_part = ms.split(":", 2)[1].strip() if (ms.startswith("AUTH:") or ms.startswith("BANNED:")) and ":" in ms else ms
            if name_part.lower() != t_low:
                kept.append(ms)
        supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", lg_code).execute()
    clear_db_cache()

def record_league_member(league_code, username, all_leagues, packed_pw=""):
    if not supabase or not username: return
    if league_code == "GLOBAL":
        if packed_pw:
            try:
                cur_m = (all_leagues.get("GLOBAL", {}).get("members") or "").split(",")
                kept = [x.strip() for x in cur_m if x.strip() and not x.strip().lower().startswith(f"auth:{username.lower()}:")]
                kept.append(f"AUTH:{username}:{packed_pw}")
                if "GLOBAL" in all_leagues:
                    supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", "GLOBAL").execute()
                else:
                    supabase.table("leagues").insert({"league_name": "GLOBAL", "invite_code": "GLOBAL", "creator_username": "SYSTEM", "selected_fights": "", "prize_note": "", "members": ",".join(kept)}).execute()
                clear_db_cache()
            except Exception: pass
        return
    lg = all_leagues.get(league_code)
    if not lg: return
    cur_m = [x.strip() for x in (lg.get("members") or "").split(",") if x.strip()]
    existing_auth = next((x for x in cur_m if x.lower().startswith(f"auth:{username.lower()}:")), "")
    kept = [x for x in cur_m if not (x.lower() == username.lower() or x.lower().startswith(f"auth:{username.lower()}:"))]
    if packed_pw:
        kept.append(f"AUTH:{username}:{packed_pw}")
    elif existing_auth:
        kept.append(existing_auth)
    else:
        kept.append(username)
    try:
        supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", league_code).execute()
        clear_db_cache()
    except Exception: pass

def leave_or_delete_local_league(league_code, username, all_leagues):
    if not supabase or not league_code or league_code == "GLOBAL": return
    lg = all_leagues.get(league_code)
    if not lg: return
    if (lg.get("creator_username") or "").strip().lower() == username.strip().lower():
        supabase.table("picks").delete().eq("league_code", league_code).execute()
        supabase.table("fights").delete().eq("league_scope", league_code).execute()
        supabase.table("leagues").delete().eq("league_name", league_code).execute()
        supabase.table("leagues").delete().eq("league_name", f"CHAT_{league_code}").execute()
    else:
        supabase.table("picks").delete().eq("league_code", league_code).ilike("username", username.strip()).execute()
        kept = []
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            if not ms: continue
            n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
            if n_part.lower() != username.strip().lower():
                kept.append(ms)
        supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", league_code).execute()
    clear_db_cache()

def get_user_local_leagues(username, all_picks, all_leagues):
    u_low = (username or "").strip().lower()
    if not u_low: return []
    found = set()
    for p in all_picks:
        if (p.get("username") or "").strip().lower() == u_low:
            lc = (p.get("league_code") or "GLOBAL").strip().upper()
            if lc and lc != "GLOBAL": found.add(lc)
    for lc, lg in all_leagues.items():
        if lc == "GLOBAL" or (lg.get("invite_code") or "") in ["REQ-PENDING", "CHAT-WALL"]: continue
        if (lg.get("creator_username") or "").strip().lower() == u_low: found.add(lc)
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
            if n_part.lower() == u_low: found.add(lc)
    return sorted(found)

def get_league_roster(league_code, all_leagues, all_picks):
    roster = {}
    lg = all_leagues.get(league_code, {})
    cr = (lg.get("creator_username") or "").strip()
    if cr and cr != "SYSTEM": roster[cr.lower()] = cr
    for m in (lg.get("members") or "").split(","):
        ms = m.strip()
        if not ms or ms.startswith("BANNED:"): continue
        n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
        if n_part: roster.setdefault(n_part.lower(), n_part)
    for p in all_picks:
        if (p.get("league_code") or "").strip().upper() == league_code:
            u = (p.get("username") or "").strip()
            if u: roster.setdefault(u.lower(), u)
    return sorted(roster.values(), key=lambda x: x.lower())

def encode_logo_to_b64(uploaded_file):
    if not uploaded_file: return ""
    try:
        uploaded_file.seek(0)
        img = Image.open(uploaded_file).convert("RGBA")
        img.thumbnail((160, 160))
        buf = io.BytesIO(); img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception: return ""

def pack_league_branding(prize_txt="", logo_b64="", sponsor_txt="", sponsor_logo_b64="", sponsors_list=None, hof_txt=""):
    parts = [(prize_txt or "").strip()]
    if logo_b64:
        parts.append(f"LOGO::{logo_b64}")
    if (sponsor_txt or "").strip():
        parts.append(f"SPON::{sponsor_txt.strip()}")
    if sponsor_logo_b64:
        parts.append(f"SLOGO::{sponsor_logo_b64}")
    for idx, sp_item in enumerate(sponsors_list or []):
        st_v = (sp_item.get("text") or "").strip()
        sl_v = sp_item.get("logo") or ""
        if st_v:
            parts.append(f"SPON{idx+2}::{st_v}")
        if sl_v:
            parts.append(f"SLOGO{idx+2}::{sl_v}")
    if (hof_txt or "").strip():
        parts.append(f"HOF::{hof_txt.strip()}")
    return "::".join(parts)

def unpack_league_branding(raw_val):
    s = (raw_val or "").strip()
    if not s:
        return "", "", "", "", [], ""
    segs = s.split("::")
    prize = segs[0].strip()
    logo_b64, spon_txt, slogo_b64, hof_txt = "", "", "", ""
    s2_t, s2_l, s3_t, s3_l = "", "", "", ""
    i = 1
    while i < len(segs) - 1:
        tag, val = segs[i], segs[i + 1]
        if tag == "LOGO": logo_b64 = val
        elif tag == "SPON": spon_txt = val
        elif tag == "SLOGO": slogo_b64 = val
        elif tag == "SPON2": s2_t = val
        elif tag == "SLOGO2": s2_l = val
        elif tag == "SPON3": s3_t = val
        elif tag == "SLOGO3": s3_l = val
        elif tag == "HOF": hof_txt = val
        i += 2
    extra_sponsors = []
    if s2_t or s2_l: extra_sponsors.append({"text": s2_t, "logo": s2_l})
    if s3_t or s3_l: extra_sponsors.append({"text": s3_t, "logo": s3_l})
    return prize, logo_b64, spon_txt, slogo_b64, extra_sponsors, hof_txt

def get_all_sponsors_for_league(spon_txt, slogo_b64, extra_sponsors):
    items = []
    if spon_txt or slogo_b64:
        items.append({"text": spon_txt, "logo": slogo_b64})
    for ex in (extra_sponsors or []):
        if ex.get("text") or ex.get("logo"):
            items.append(ex)
    return items

def render_branded_league_header(league_name, prize_txt="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None, hof_txt=""):
    if logo_b64:
        c1, c2 = st.columns([0.75, 5])
        try: c1.image(io.BytesIO(base64.b64decode(logo_b64)), width=62)
        except Exception: pass
        c2.info(f"🏆 **{league_name} Group Prize / Bragging Rights:** {prize_txt or 'Bragging Rights'} *(Handled offline by host)*")
    elif prize_txt:
        st.info(f"🏆 **{league_name} Group Prize / Bragging Rights:** {prize_txt} *(Handled offline by host)*")
    if hof_txt:
        st.markdown(f"<div class='hof-strip'>🏅 <strong>Club Hall of Fame:</strong> {hof_txt}</div>", unsafe_allow_html=True)
    all_sp = get_all_sponsors_for_league(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        slot = all_sp[int(time.time() // 8) % len(all_sp)]
        spon_img_html = f"<img src='data:image/png;base64,{slot['logo']}' style='height:42px; width:auto; border-radius:6px; object-fit:contain; flex-shrink:0;'/>" if slot.get("logo") else ""
        spon_body = slot.get("text") or f"Official Event Partner | {league_name}"
        rot_tag = f" ({(int(time.time() // 8) % len(all_sp)) + 1}/{len(all_sp)})" if len(all_sp) > 1 else ""
        st.markdown(f"<div class='sponsor-card'>{spon_img_html}<div style='min-width:0;'><div style='font-size:10.5px; text-transform:uppercase; letter-spacing:1px; color:#e5c158; font-weight:700;'>🤝 Official Local Sponsor{rot_tag}</div><div style='font-size:13.5px; color:#f8fafc; font-weight:600; line-height:1.3;'>{spon_body}</div></div></div>", unsafe_allow_html=True)

def build_local_invite_link(league_code, invite_code):
    parsed = urllib.parse.urlparse(APP_SHARE_URL)
    q = urllib.parse.urlencode({"league": league_code, "code": invite_code})
    return urllib.parse.urlunparse((parsed.scheme or "https", parsed.netloc, parsed.path or "/", "", q, ""))

def build_tv_display_link(league_code):
    parsed = urllib.parse.urlparse(APP_SHARE_URL)
    q = urllib.parse.urlencode({"view": "tv", "league": league_code})
    return urllib.parse.urlunparse((parsed.scheme or "https", parsed.netloc, parsed.path or "/", "", q, ""))

def build_host_magic_link(league_code, host_user, host_pw):
    parsed = urllib.parse.urlparse(APP_SHARE_URL)
    q = urllib.parse.urlencode({"league": league_code, "host": host_user, "key": host_pw})
    return urllib.parse.urlunparse((parsed.scheme or "https", parsed.netloc, parsed.path or "/", "", q, ""))

def generate_qr_png_bytes(url, logo_b64=""):
    qr = qrcode.QRCode(version=2, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=3)
    qr.add_data(url); qr.make(fit=True)
    img = qr.make_image(fill_color="#06070a", back_color="#ffffff").convert("RGBA")
    active_logo = logo_b64 or get_default_brand_logo_b64()
    if active_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(active_logo))).convert("RGBA")
            sz = img.size[0] // 4
            lg.thumbnail((sz, sz))
            pad = Image.new("RGBA", (lg.size[0] + 10, lg.size[1] + 10), "#ffffff")
            pad.paste(lg, (5, 5), lg)
            img.paste(pad, ((img.size[0] - pad.size[0]) // 2, (img.size[1] - pad.size[1]) // 2), pad)
        except Exception: pass
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return buf.getvalue()

def generate_a4_poster_pdf_bytes(league_code, invite_code, url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    w, h = 1240, 1754
    poster = Image.new("RGB", (w, h), "#06070a")
    draw = ImageDraw.Draw(poster)
    draw.rectangle([34, 34, w - 34, h - 34], outline="#d4af37", width=10)
    draw.rectangle([48, 48, w - 48, 375], fill="#0d1017", outline="#8c6d1f", width=3)
    draw.rectangle([48, 355, w - 48, 375], fill="#7f1d1d")
    active_logo = logo_b64 or get_default_brand_logo_b64()
    y_cursor = 125
    if active_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(active_logo))).convert("RGBA")
            lg.thumbnail((175, 175))
            poster.paste(lg, ((w - lg.size[0]) // 2, 56), lg)
            y_cursor = 262
        except Exception: pass
    draw.text((w // 2, y_cursor), "RINGSIDE BOXING FIGHT PREDICTOR", fill="#ffffff", anchor="mm", font_size=40)
    draw.text((w // 2, y_cursor + 56), f"OFFICIAL PRIVATE LEAGUE: {league_code}", fill="#e5c158", anchor="mm", font_size=34)
    qr_img = Image.open(io.BytesIO(generate_qr_png_bytes(url, active_logo))).convert("RGB").resize((630, 630))
    draw.rectangle([(w - 654) // 2, 405, (w + 654) // 2, 1059], outline="#d4af37", width=6)
    poster.paste(qr_img, ((w - 630) // 2, 417))
    draw.text((w // 2, 1115), "SCAN WITH YOUR PHONE CAMERA TO ENTER (100% FREE)", fill="#4ade80", anchor="mm", font_size=31)
    draw.text((w // 2, 1190), f"LEAGUE: {league_code}   |   CODE: {invite_code}", fill="#e5c158", anchor="mm", font_size=38)
    if prize_note:
        draw.text((w // 2, 1265), f"GROUP PRIZE: {prize_note[:52]}", fill="#ffffff", anchor="mm", font_size=30)
    draw.text((w // 2, 1345), "WIN = +5 PTS  |  METHOD = +3 PTS  |  ROUND BAND = +5 PTS", fill="#cbd5e1", anchor="mm", font_size=25)
    all_sp = get_all_sponsors_for_league(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        draw.rectangle([72, 1410, w - 72, 1605], fill="#0d1017", outline="#d4af37", width=3)
        hdr_lbl = "OFFICIAL LOCAL EVENT SPONSORS" if len(all_sp) > 1 else "OFFICIAL LOCAL EVENT SPONSOR"
        draw.text((w // 2, 1440), hdr_lbl, fill="#e5c158", anchor="mm", font_size=22)
        col_w = (w - 160) // len(all_sp)
        for idx, sp in enumerate(all_sp[:3]):
            scx = 80 + col_w * idx + col_w // 2
            max_chars = max(22, 62 // len(all_sp))
            if sp.get("logo"):
                try:
                    slg = Image.open(io.BytesIO(base64.b64decode(sp["logo"]))).convert("RGBA")
                    slg.thumbnail((105, 76))
                    poster.paste(slg, (scx - slg.size[0] // 2, 1465), slg)
                    if sp.get("text"):
                        draw.text((scx, 1568), sp["text"][:max_chars], fill="#ffffff", anchor="mm", font_size=20 if len(all_sp) > 1 else 24)
                except Exception:
                    if sp.get("text"):
                        draw.text((scx, 1515), sp["text"][:max_chars], fill="#ffffff", anchor="mm", font_size=21 if len(all_sp) > 1 else 26)
            elif sp.get("text"):
                draw.text((scx, 1515), sp["text"][:max_chars], fill="#ffffff", anchor="mm", font_size=21 if len(all_sp) > 1 else 26)
    draw.text((w // 2, 1668), "100% Free to Play  |  Entertainment Only  |  18+ GambleAware.org", fill="#94a3b8", anchor="mm", font_size=23)
    buf = io.BytesIO(); poster.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()

def render_unpicked_reminder_box(league_code, invite_code, unpicked_names, key_prefix="rem"):
    if not unpicked_names:
        return
    inv_url = build_local_invite_link(league_code, invite_code)
    names_str = ", ".join(unpicked_names)
    rem_msg = f"🔔 LAST BELL REMINDER ({league_code}): {names_str} — get your fight night picks locked in before ringwalk!\n\nTap here to submit (100% Free):\n{inv_url}"
    with st.expander(f"🔔 Last Bell Reminder — {len(unpicked_names)} Player(s) Still Need to Pick", expanded=False):
        st.caption(f"Still awaiting picks from: **{names_str}**")
        st.code(rem_msg, language="text")
        st.link_button("📲 Send Reminder on WhatsApp", build_whatsapp_url(rem_msg), use_container_width=True)

ROUND_GROUP_MAP = {2: "Early (Rds 1–4)", 6: "Mid (Rds 5–8)", 10: "Late (Rds 9–12)"}
ROUND_GROUP_PILLS = ["⚡ Early (Rds 1–4)", "🔥 Mid (Rds 5–8)", "🏁 Late (Rds 9–12)"]

def round_num_to_group_code(r_val):
    if r_val is None: return None
    try:
        r = int(r_val)
        return 2 if r <= 4 else (6 if r <= 8 else 10)
    except Exception: return None

def format_round_group_label(r_val):
    gc = round_num_to_group_code(r_val)
    return ROUND_GROUP_MAP.get(gc, f"Rd {r_val}") if gc else ""

def build_whatsapp_url(msg_text):
    wa_host = ".".join(["api", "whatsapp", "com"])
    return urllib.parse.urlunparse(("https", wa_host, "/send", "", urllib.parse.urlencode({"text": msg_text}), ""))

def build_social_urls(msg_text, link_url):
    x_host = ".".join(["twitter", "com"])
    fb_host = ".".join(["www", "facebook", "com"])
    tg_host = ".".join(["t", "me"])
    x_u = urllib.parse.urlunparse(("https", x_host, "/intent/tweet", "", urllib.parse.urlencode({"text": msg_text}), ""))
    fb_u = urllib.parse.urlunparse(("https", fb_host, "/sharer/sharer.php", "", urllib.parse.urlencode({"u": link_url, "quote": msg_text}), ""))
    tg_u = urllib.parse.urlunparse(("https", tg_host, "/share/url", "", urllib.parse.urlencode({"url": link_url, "text": msg_text}), ""))
    return x_u, fb_u, tg_u

def render_local_invite_kit(league_code, invite_code, key_suffix="kit", prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    inv_url = build_local_invite_link(league_code, invite_code)
    tv_url = build_tv_display_link(league_code)
    all_sp = get_all_sponsors_for_league(spon_txt, slogo_b64, extra_sponsors)
    sp_names = " | ".join([s["text"] for s in all_sp if s.get("text")])
    prize_line = f"\n🏆 Group Prize: {prize_note} (Handled offline by host)" if prize_note else ""
    spon_line = f"\n🤝 Sponsored by: {sp_names}" if sp_names else ""
    msg = f"🥊 Join my Private Boxing Fight Predictor: {league_code}!{prize_line}{spon_line}\n\n100% Free to play — tap this link to enter:\n{inv_url}\n\n(Or enter League: {league_code} & Code: {invite_code})"
    x_u, fb_u, tg_u = build_social_urls(msg, inv_url)
    c1, c2 = st.columns([1.15, 2.3])
    c1.image(generate_qr_png_bytes(inv_url, logo_b64), caption=f"Scan to join {league_code}", width=185)
    c1.download_button("📥 Download QR Card (.png)", generate_qr_png_bytes(inv_url, logo_b64), f"{league_code.lower()}-qr.png", "image/png", key=f"dl_qr_{key_suffix}", use_container_width=True)
    c1.download_button("🖨️ Printable A4 Poster (.pdf)", generate_a4_poster_pdf_bytes(league_code, invite_code, inv_url, prize_note, logo_b64, spon_txt, slogo_b64, extra_sponsors), f"{league_code.lower()}-poster.pdf", "application/pdf", key=f"dl_pdf_{key_suffix}", use_container_width=True)
    c2.markdown("**One-Tap Direct Invite Link:**")
    c2.code(inv_url, language="text")
    c2.markdown("**📺 Venue Big-Screen TV Display Link (Auto-Refreshes Every 30s):**")
    c2.code(tv_url, language="text")
    c2.markdown("**Ready-to-Send Invite Message:**")
    c2.code(msg, language="text")
    b1, b2, b3, b4 = c2.columns(4)
    b1.link_button("📲 WhatsApp", build_whatsapp_url(msg), use_container_width=True)
    b2.link_button("𝕏 X", x_u, use_container_width=True)
    b3.link_button("📘 Facebook", fb_u, use_container_width=True)
    b4.link_button("✈️ Telegram", tg_u, use_container_width=True)

def build_share_slip_text(username, league_code, user_picks_list, fight_lookup, invite_code=""):
    title = "Main Pro Predictor" if league_code == "GLOBAL" else league_code
    lines = [f"🥊 {username}'s Fight Night Picks ({title}):"]
    for p in user_picks_list:
        f = fight_lookup.get(p["fight_id"])
        if f:
            m_txt = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
            r_txt = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
            lines.append(f"• {f['fighter_a']} vs {f['fighter_b']}: {p['pick_winner']}{m_txt}{r_txt}")
    join_url = build_local_invite_link(league_code, invite_code) if (league_code != "GLOBAL" and invite_code) else APP_SHARE_URL
    lines.append(f"\nPlay 100% Free & Beat My Picks 👉 {join_url}")
    return "\n".join(lines)

@st.dialog("✅ Picks Locked In!")
def show_confirmation_modal(username, league_code, picks_list, fight_lookup, invite_code="", logo_b64=""):
    disp_logo = logo_b64 or get_default_brand_logo_b64()
    if disp_logo:
        try: st.image(io.BytesIO(base64.b64decode(disp_logo)), width=68)
        except Exception: pass
    st.markdown(f"### Good luck, **{username}**!")
    st.caption(f"Predictor: **{league_code}** • **{len(picks_list)}** fight(s) locked in.")
    for p in picks_list:
        f = fight_lookup.get(p["fight_id"], {})
        if f:
            m_str = f"({p['pick_method']})" if p["pick_method"] != "Draw" else ""
            r_str = f"• {format_round_group_label(p['pick_round'])}" if p["pick_method"] == "KO/TKO" and p["pick_round"] else ""
            st.markdown(f"🥊 **{p['pick_winner']}** {m_str} {r_str}")
    st.divider()
    share_msg = build_share_slip_text(username, league_code, picks_list, fight_lookup, invite_code)
    share_lnk = build_local_invite_link(league_code, invite_code) if (league_code != "GLOBAL" and invite_code) else APP_SHARE_URL
    x_u, fb_u, tg_u = build_social_urls(share_msg, share_lnk)
    st.code(share_msg, language="text")
    c1, c2, c3, c4 = st.columns(4)
    c1.link_button("📲 WhatsApp", build_whatsapp_url(share_msg), use_container_width=True)
    c2.link_button("𝕏 X", x_u, use_container_width=True)
    c3.link_button("📘 Facebook", fb_u, use_container_width=True)
    c4.link_button("✈️ Telegram", tg_u, use_container_width=True)
    render_affiliate_banner()
    render_amazon_banner()
    if TIP_JAR_URL:
        st.link_button("🎤 Enjoying the Free Predictor? Tip the Promoter", TIP_JAR_URL, use_container_width=True)
    if st.button("View My Full Slip", type="primary", use_container_width=True):
        st.rerun()

def format_uk_dual_odds(odds_str):
    s = str(odds_str or "").strip()
    if not s or s.upper() == "TBC": return "Odds TBC"
    if "(" in s: return s
    try:
        if "/" in s:
            num, den = map(float, s.split("/")); dec = round((num / den) + 1.0, 2); return f"{s} ({dec:.2f})"
        dec = float(s)
        if dec > 1.0:
            frac = f"{round(dec - 1.0, 2)}/1".replace(".0/1", "/1"); return f"{frac} ({dec:.2f})"
    except Exception: pass
    return s

def is_locked(lock_time_str):
    if not lock_time_str: return False
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= dt
    except Exception: return False

def format_fight_times(lock_time_str):
    if not lock_time_str: return "Time TBC"
    try:
        dt_utc = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt_utc.tzinfo is None: dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        return f"{dt_utc.astimezone(ZoneInfo('Europe/London')).strftime('%a %d %b, %I:%M %p')} UK"
    except Exception: return str(lock_time_str)

def generate_podium_recap_png_bytes(league_title, timeframe_lbl, df_standings, total_players, logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    W, H = 1080, 1080
    cx = W // 2
    img = Image.new("RGB", (W, H), "#06070a")
    draw = ImageDraw.Draw(img)

    draw.rectangle([28, 28, W - 28, H - 28], outline="#d4af37", width=8)
    draw.rectangle([42, 42, W - 42, 275], fill="#0d1017", outline="#8c6d1f", width=2)
    draw.rectangle([42, 263, W - 42, 275], fill="#7f1d1d")

    active_logo = logo_b64 or get_default_brand_logo_b64()
    y_txt = 108
    if active_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(active_logo))).convert("RGBA")
            lg.thumbnail((112, 112))
            img.paste(lg, ((W - lg.size[0]) // 2, 50), lg)
            y_txt = 188
        except Exception:
            pass

    draw.text((cx, y_txt), "OFFICIAL FIGHT NIGHT PODIUM", fill="#e5c158", anchor="mm", font_size=26)
    draw.text((cx, y_txt + 42), f"{league_title.upper()}  |  {total_players} PLAYERS", fill="#ffffff", anchor="mm", font_size=34)

    medals = [
        ("#36290d", "#d4af37", "#f3d98b", "1ST PLACE  |  CHAMPION"),
        ("#161d2e", "#94a3b8", "#e2e8f0", "2ND PLACE  |  RUNNER-UP"),
        ("#261912", "#b45309", "#fdba74", "3RD PLACE  |  BRONZE"),
    ]
    top_n = min(3, len(df_standings))
    y_card = 305
    for idx in range(top_n):
        row = df_standings.iloc[idx]
        bg_c, bd_c, fg_c, role_lbl = medals[idx]
        draw.rounded_rectangle([68, y_card, W - 68, y_card + 162], radius=18, fill=bg_c, outline=bd_c, width=4)
        draw.text((104, y_card + 36), role_lbl, fill=fg_c, anchor="lm", font_size=20)
        draw.text((104, y_card + 86), str(row["Player"])[:22], fill="#ffffff", anchor="lm", font_size=46)
        draw.text((104, y_card + 132), f"{row['Exact Calls']} Exact Calls  |  {row['Winners']} Winners", fill="#cbd5e1", anchor="lm", font_size=21)
        draw.text((W - 104, y_card + 74), f"{row['Total Points']}", fill="#e5c158", anchor="rm", font_size=56)
        draw.text((W - 104, y_card + 122), "POINTS", fill=fg_c, anchor="rm", font_size=20)
        y_card += 182

    all_sp = get_all_sponsors_for_league(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        draw.rounded_rectangle([68, 862, W - 68, 982], radius=14, fill="#0d1017", outline="#d4af37", width=2)
        draw.text((cx, 888), "OFFICIAL LOCAL EVENT SPONSORS" if len(all_sp) > 1 else "OFFICIAL LOCAL EVENT SPONSOR", fill="#e5c158", anchor="mm", font_size=18)
        sp_joined = "  |  ".join([s["text"] for s in all_sp if s.get("text")])
        if len(all_sp) == 1 and all_sp[0].get("logo"):
            try:
                slg = Image.open(io.BytesIO(base64.b64decode(all_sp[0]["logo"]))).convert("RGBA")
                slg.thumbnail((72, 52))
                img.paste(slg, ((W - slg.size[0]) // 2, 904), slg)
                if sp_joined:
                    draw.text((cx, 964), sp_joined[:62], fill="#ffffff", anchor="mm", font_size=20)
            except Exception:
                if sp_joined:
                    draw.text((cx, 932), sp_joined[:62], fill="#ffffff", anchor="mm", font_size=22)
        elif sp_joined:
            draw.text((cx, 932), sp_joined[:68], fill="#ffffff", anchor="mm", font_size=21)
    else:
        clean_tf = re.sub(r"[^\w\s\-/()]", "", str(timeframe_lbl)).strip()
        draw.text((cx, 915), f"{clean_tf}  |  PLAY 100% FREE NEXT FIGHT NIGHT", fill="#cbd5e1", anchor="mm", font_size=24)

    draw.text((cx, 1020), "RINGSIDE BOXING PREDICTOR  |  UK-BOXING-PREDICTOR.STREAMLIT.APP", fill="#94a3b8", anchor="mm", font_size=20)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

def parse_schedule_lines(raw_text, default_dt_str, uk_tz):
    try:
        default_iso = datetime.strptime(default_dt_str.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=uk_tz).astimezone(timezone.utc).isoformat()
    except Exception:
        default_iso = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    parsed_bouts = []
    for line in (raw_text or "").splitlines():
        clean_ln = re.sub(r"^[\s•\-\*\d\.\)]+", "", line.strip())
        if not clean_ln:
            continue
        line_iso = default_iso
        if "|" in clean_ln:
            dt_part, bout_part = clean_ln.split("|", 1)
            dt_s = dt_part.strip()
            for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
                try:
                    dt_parsed = datetime.strptime(dt_s, fmt)
                    if fmt == "%Y-%m-%d":
                        dt_parsed = dt_parsed.replace(hour=19, minute=30)
                    line_iso = dt_parsed.replace(tzinfo=uk_tz).astimezone(timezone.utc).isoformat()
                    clean_ln = bout_part.strip()
                    break
                except Exception:
                    pass
        t_match = re.search(r"\(([^)]+)\)\s*$", clean_ln)
        b_note = t_match.group(1).strip() if t_match else ""
        clean_ln = re.sub(r"\s*\([^)]+\)\s*$", "", clean_ln).strip()
        m_vs = re.split(r"\bvs\.?\b", clean_ln, maxsplit=1, flags=re.IGNORECASE)
        if len(m_vs) == 2 and m_vs[0].strip() and m_vs[1].strip():
            parsed_bouts.append((m_vs[0].strip(), m_vs[1].strip(), b_note, line_iso))
    return parsed_bouts

def is_double_points_fight(fight):
    return "[2X]" in str((fight or {}).get("title_info") or "").upper()

def clean_title_text(title_str):
    return re.sub(r"\s*\[2X\]\s*", "", str(title_str or ""), flags=re.IGNORECASE).strip()

def post_league_chat_msg(league_code, username, msg_text):
    if not supabase or not username or not is_clean_text(msg_text, max_len=140):
        return False
    chat_key = f"CHAT_{league_code.strip().upper()}"
    ts_uk = datetime.now(ZoneInfo("Europe/London")).strftime("%a %H:%M")
    safe_msg = msg_text.strip().replace("|", "/").replace(";;", ";")
    new_entry = f"{ts_uk}|{username.strip()}|{safe_msg}"
    try:
        res = supabase.table("leagues").select("prize_note").eq("league_name", chat_key).execute()
        rows = res.data or []
        existing = [x for x in (rows[0].get("prize_note") or "").split(";;") if x.strip()] if rows else []
        updated = (existing + [new_entry])[-25:]
        if rows:
            supabase.table("leagues").update({"prize_note": ";;".join(updated)}).eq("league_name", chat_key).execute()
        else:
            supabase.table("leagues").insert({"league_name": chat_key, "invite_code": "CHAT-WALL", "creator_username": "SYSTEM", "selected_fights": "", "prize_note": ";;".join(updated), "members": ""}).execute()
        clear_db_cache()
        return True
    except Exception:
        return False

def render_ringside_corner(league_code, all_leagues, current_user="", is_admin=False):
    chat_key = f"CHAT_{league_code.strip().upper()}"
    raw_chat = (all_leagues.get(chat_key, {}).get("prize_note") or "").strip()
    raw_items = [x for x in raw_chat.split(";;") if len(x.split("|", 2)) == 3]
    lg_host = (all_leagues.get(league_code, {}).get("creator_username") or "").strip().lower()
    can_mod = is_admin or (current_user and lg_host == current_user.strip().lower())
    with st.expander(f"💬 Ringside Corner — Fight Night Chat ({len(raw_items)})", expanded=(len(raw_items) > 0)):
        if raw_items:
            start_idx = max(0, len(raw_items) - 15)
            for real_idx in range(start_idx, len(raw_items)):
                ts_s, u_s, txt_s = raw_items[real_idx].split("|", 2)
                msg_html = f"<div style='background:#0d1017; border-left:3px solid #d4af37; padding:7px 11px; border-radius:8px; margin-bottom:6px; font-size:13px;'><strong style='color:#f3d98b;'>{u_s}</strong> <span style='color:#6b7280; font-size:11px;'>({ts_s} UK)</span><br/><span style='color:#f3f4f6;'>{txt_s}</span></div>"
                if can_mod and supabase:
                    mc1, mc2 = st.columns([6.5, 0.7])
                    mc1.markdown(msg_html, unsafe_allow_html=True)
                    if mc2.button("🗑️", key=f"del_msg_{league_code}_{real_idx}", help="Delete this message"):
                        kept_items = [m for i, m in enumerate(raw_items) if i != real_idx]
                        supabase.table("leagues").update({"prize_note": ";;".join(kept_items)}).eq("league_name", chat_key).execute()
                        clear_db_cache(); st.rerun()
                else:
                    st.markdown(msg_html, unsafe_allow_html=True)
        else:
            st.caption("🥊 Quiet at ringside so far — share your fight night thoughts below!")
        if current_user:
            with st.form(f"ringside_form_{league_code}", clear_on_submit=True):
                c_in, c_btn = st.columns([3.5, 1])
                msg_in = c_in.text_input("Share a thought (max 140 chars):", placeholder="e.g. Expecting a Mid-round stoppage tonight! 🔥", label_visibility="collapsed")
                if c_btn.form_submit_button("💬 Post", type="primary", use_container_width=True) and msg_in.strip():
                    if post_league_chat_msg(league_code, current_user, msg_in):
                        st.rerun()
                    else:
                        st.warning("⚠️ Please keep messages respectful and under 140 characters.")
        if can_mod and raw_items:
            if st.button("🧹 Clear Ringside Corner", key=f"clr_chat_{league_code}") and supabase:
                supabase.table("leagues").update({"prize_note": ""}).eq("league_name", chat_key).execute()
                clear_db_cache(); st.rerun()

def get_tiered_date_bucket(lock_time_str):
    if not lock_time_str:
        return "Y-9999", "TBC", datetime.max.replace(tzinfo=timezone.utc)
    try:
        dt_utc = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt_utc.tzinfo is None: dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        dt_uk, now_uk = dt_utc.astimezone(ZoneInfo("Europe/London")), datetime.now(ZoneInfo("Europe/London"))
        if dt_uk.year < now_uk.year: return f"Y-{dt_uk.year}", f"📁 {dt_uk.year}", dt_utc
        if (dt_uk.year, dt_uk.month) < (now_uk.year, now_uk.month): return f"M-{dt_uk.strftime('%Y-%m')}", f"📂 {dt_uk.strftime('%b %Y')}", dt_utc
        return f"D-{dt_uk.strftime('%Y-%m-%d')}", dt_uk.strftime("%a %d %b"), dt_utc
    except Exception:
        return "Y-9999", str(lock_time_str)[:10], datetime.max.replace(tzinfo=timezone.utc)

def get_countdown_badge(lock_time_str, status="OPEN"):
    if status == "CANCELLED": return "<span class='badge-pill' style='background:#1f2937; color:#cbd5e1;'>🚫 CANCELLED</span>"
    if status == "FINISHED": return "<span class='badge-pill' style='background:#064e3b; color:#6ee7b7;'>✅ FINAL</span>"
    if not lock_time_str: return "<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ UPCOMING</span>"
    try:
        dt = datetime.fromisoformat(str(lock_time_str).replace(" ", "T").replace("Z", "+00:00"))
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        diff = (dt - datetime.now(timezone.utc)).total_seconds()
        if diff <= 0:
            return "<span class='badge-pill' style='background:#1f2937; color:#e5e7eb;'>⏳ AWAITING RESULT</span>" if diff <= -28800 else "<span class='badge-pill' style='background:#7f1d1d; color:#fecdd3;'>🔒 LOCKED</span>"
        mins = int(diff // 60); hrs, rem_m = mins // 60, mins % 60
        if hrs >= 48: return f"<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ {hrs // 24}d {hrs % 24}h</span>"
        if hrs >= 1: return f"<span class='badge-pill' style='background:#451a03; color:#fde68a;'>⏰ {hrs}h {rem_m}m</span>"
        return f"<span class='badge-pill' style='background:#7f1d1d; color:#fecdd3;'>🔥 {max(1, rem_m)}m left!</span>"
    except Exception: return "<span class='badge-pill' style='background:#172554; color:#93c5fd;'>⏳ OPEN</span>"

def calculate_fight_points(pick, fight):
    if not fight or fight.get("status") != "FINISHED": return 0, False
    mult = 2 if is_double_points_fight(fight) else 1
    act_w, act_m, act_r = fight.get("actual_winner"), fight.get("actual_method"), fight.get("actual_round")
    p_w, p_m, p_r = pick.get("pick_winner"), pick.get("pick_method"), pick.get("pick_round")
    if act_w == "Draw": return (15 * mult, True) if p_w == "Draw" else (0, False)
    if p_w != act_w: return 0, False
    pts = 5
    if p_m in [None, "Winner", "Winner Only"]: return pts * mult, False
    if act_m == "Decision" and p_m == "Decision": return 8 * mult, True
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
            scored += 1; fp, ex = calculate_fight_points(p, f); pts += fp; exact += (1 if ex else 0)
            if fp > 0: wins += 1; streak += 1; best = max(best, streak)
            else: streak = 0
    return {"pts": pts, "exact": exact, "wins": wins, "scored": scored, "acc": round(100 * wins / scored) if scored else 0, "streak": best}

def render_odds_and_crowd(fight, all_picks):
    fp = [p for p in all_picks if p["fight_id"] == fight["id"]]
    tot = len(fp)
    oa = format_uk_dual_odds(fight.get("odds_a"))
    ob = format_uk_dual_odds(fight.get("odds_b"))
    has_odds = (oa != "Odds TBC" or ob != "Odds TBC")
    if tot == 0 and not has_odds:
        st.caption("📊 **Crowd Insight:** Be the first to lock in a pick on this bout.")
        return
    if tot == 0:
        st.markdown(f"<div class='odds-strip'><span>🟥 <strong>{fight['fighter_a']}</strong>: {oa}</span><span>🟦 <strong>{fight['fighter_b']}</strong>: {ob}</span></div>", unsafe_allow_html=True)
        return
    ca = sum(1 for p in fp if p["pick_winner"] == fight["fighter_a"])
    cb = sum(1 for p in fp if p["pick_winner"] == fight["fighter_b"])
    pa, pb = round(100 * ca / tot), round(100 * cb / tot)
    pd_pct = max(0, 100 - pa - pb)
    ko_c = sum(1 for p in fp if p.get("pick_method") == "KO/TKO")
    dec_c = sum(1 for p in fp if p.get("pick_method") == "Decision")
    ko_p = round(100 * ko_c / max(1, ko_c + dec_c)) if (ko_c + dec_c) else 0
    odds_html = f"<div class='odds-strip'><span>🟥 <strong>{oa}</strong></span><span style='color:#9ca3af;'>Bookie Odds</span><span>🟦 <strong>{ob}</strong></span></div>" if has_odds else ""
    st.markdown(f"{odds_html}<div style='font-size:12px; color:#d1d5db; margin:3px 0 4px 0;'>📊 <strong>Crowd ({tot}):</strong> 🟥 <strong>{pa}%</strong> • 🟦 <strong>{pb}%</strong> • 💥 {ko_p}% KO</div><div style='display:flex; height:7px; border-radius:6px; overflow:hidden; background:#181d2b; margin-bottom:8px;'><div style='width:{pa}%; background:#9f1239;'></div><div style='width:{pd_pct}%; background:#4b5563;'></div><div style='width:{pb}%; background:#1d4ed8;'></div></div>", unsafe_allow_html=True)

VENUE_OFFER_HTML = """
<div class='venue-showcase'>
    <div style='color:#e5c158; font-weight:800; font-size:14px; margin-bottom:6px; letter-spacing:0.3px;'>🏟️ FOR BOXING CLUBS, GYMS, PUBS &amp; PROMOTERS — 100% FREE SETUP</div>
    <div style='font-size:12.5px; color:#e5e7eb; line-height:1.55;'>
        • <strong>🥊 Custom Show Card or Full Season Schedule:</strong> Pre-loaded with your home show bouts, white-collar card, or multi-night Saturday schedule.<br/>
        • <strong>📺 Live Venue Big-Screen TV Mode:</strong> Auto-refreshing full-screen leaderboard with QR code &amp; rotating local sponsors for bar TVs and ringside screens.<br/>
        • <strong>🤝 Multi-Sponsor Showcase &amp; Printable A4 QR Poster (.pdf):</strong> Feature up to 3 local sponsors on your live card, poster, and Sunday Winner Podium graphic.
    </div>
</div>
"""

def render_concierge_setup_box(key_prefix="front", show_banner_above=False):
    if show_banner_above:
        st.markdown(VENUE_OFFER_HTML, unsafe_allow_html=True)
    with st.expander("📩 Request Your Free Club, Gym or Pub Predictor + Sponsor Poster Setup (Delivered by Email)", expanded=False):
        if not show_banner_above:
            st.markdown(VENUE_OFFER_HTML, unsafe_allow_html=True)
        if TIP_JAR_URL:
            st.link_button("🎤 Optional: Tip the Promoter", TIP_JAR_URL, use_container_width=True)
        u1, u2 = st.columns(2)
        req_logo = u1.file_uploader("🖼️ Club / Pub Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"req_logo_{key_prefix}")
        req_slogo = u2.file_uploader("🤝 Local Sponsor Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"req_slogo_{key_prefix}")
        if req_logo: u1.image(req_logo, width=64, caption="Club Logo ✅")
        if req_slogo: u2.image(req_slogo, width=64, caption="Sponsor Logo ✅")
        with st.form(f"concierge_req_form_{key_prefix}"):
            c1, c2 = st.columns(2)
            req_org = c1.text_input("Your Name / Club / Gym / Pub", placeholder="e.g. Coach Dave • Witham ABC").strip()
            req_email = c2.text_input("Your Email Address (For Poster & Host Access Delivery)", placeholder="e.g. secretary@club.co.uk").strip()
            c3, c4 = st.columns(2)
            req_lg_name = c3.text_input("Desired Predictor Name", placeholder="e.g. WITHAMABC").strip().upper()
            req_prize = c4.text_input("Offline Prize Note (Optional)", placeholder="e.g. Free Pint / Club Merch • Handled offline").strip()
            req_spon_txt = st.text_input("🤝 Local Sponsor Name & 1-Line Promo Shoutout (Optional)", placeholder="e.g. Sponsored by Smith & Co Scaffolding — Ringside Banners & Posters").strip()
            d1, d2 = st.columns(2)
            req_date = d1.date_input("Default Event Date (Used if line has no date)", key=f"req_dt_{key_prefix}")
            req_time = d2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:00", "%H:%M").time(), key=f"req_tm_{key_prefix}")
            req_bouts = st.text_area("Fight Card or Multi-Date Schedule (1 bout per line — optional: YYYY-MM-DD HH:MM | Fighter A vs Fighter B)", placeholder="Tommy Fury vs Darren Till\n2026-12-28 20:00 | Liam Smith vs Josh Kelly\n2027-01-16 19:30 | Jack Catterall vs Regis Prograis", height=115).strip()
            tipped_chk = st.checkbox("🎤 Optional: I've left a tip for the Promoter (not required — happy to build it free!)", key=f"tip_chk_{key_prefix}")
            if st.form_submit_button("📩 Request My Free Setup by Email", type="primary", use_container_width=True):
                if len(req_org) < 2 or "@" not in req_email or "." not in req_email or len(req_bouts) < 5:
                    st.error("⚠️ Please fill in your **Name/Club**, a valid **Email Address**, and at least one **Fighter A vs Fighter B** bout.")
                else:
                    clean_code = f"REQ-{uuid.uuid4().hex[:6].upper()}"
                    safe_lg = re.sub(r"[^A-Z0-9_-]", "", req_lg_name)[:16] or clean_code
                    if safe_lg in all_leagues: safe_lg = f"{safe_lg[:11]}_{uuid.uuid4().hex[:4].upper()}"
                    dt_str = f"{req_date.isoformat()} {req_time.strftime('%H:%M')}"
                    packed_req = f"CONTACT:{req_email}||DT:{dt_str}||PRIZE:{req_prize[:60]}||SPON:{req_spon_txt[:80]}||TIP:{'Yes' if tipped_chk else 'Free'}||BOUTS:{req_bouts}"
                    stored_note = pack_league_branding(packed_req, encode_logo_to_b64(req_logo), "", encode_logo_to_b64(req_slogo))
                    if supabase:
                        try:
                            supabase.table("leagues").insert({"league_name": safe_lg, "invite_code": "REQ-PENDING", "creator_username": req_org[:30], "selected_fights": "", "prize_note": stored_note, "members": ""}).execute()
                            clear_db_cache()
                        except Exception: pass
                    send_admin_alert_email(f"🥊 Free Club/Venue Build Request: {req_org} ({safe_lg})", f"Organiser: {req_org}\nEmail: {req_email}\nLeague: {safe_lg}\nDefault Date/Time (UK): {dt_str}\nPrize: {req_prize}\nSponsor: {req_spon_txt}\nTip: {'Yes' if tipped_chk else 'Free'}\n\nSchedule / Bouts:\n{req_bouts}")
                    send_user_confirmation_email(req_email, req_org, safe_lg)
                    st.success("🎉 **Request Sent!** We've sent a confirmation email to your inbox and will reply on that same thread with your Custom Predictor, Sponsor A4 Poster & Host Access details shortly. *(Tip: Please check your **Spam/Junk** folder right now and mark `freeboxingfightnightpredictor@gmail.com` as **Not Spam** so our reply lands straight in your inbox!)*")

@st.cache_data(ttl=30, show_spinner=False)
def load_data():
    if not supabase:
        return [], {}, []
    try:
        f_res = supabase.table("fights").select("*").order("lock_time").execute()
        l_res = supabase.table("leagues").select("*").execute()
        p_res = supabase.table("picks").select("*").execute()
        fights = f_res.data or []
        leagues = {row["league_name"].strip().upper(): row for row in (l_res.data or []) if row.get("league_name")}
        picks = p_res.data or []
        return fights, leagues, picks
    except Exception:
        return [], {}, []

def clear_db_cache():
    load_data.clear()

all_fights, all_leagues, all_picks = load_data()
fight_lookup = {f["id"]: f for f in all_fights}
qp = st.query_params
qp_league = qp.get("league", "").strip().upper()
qp_code = qp.get("code", "").strip().upper()
public_choice = qp.get("view", "").strip().lower()

def get_tv_state_signature(tv_lg):
    if not supabase:
        return ""
    try:
        f_rows = supabase.table("fights").select("id,status,actual_winner,actual_method,actual_round").execute().data or []
        p_rows = supabase.table("picks").select("username,fight_id,league_code,pick_winner,pick_method,pick_round").execute().data or []
        finished_sig = sorted(
            f"{r['id']}:{r.get('status')}:{r.get('actual_winner')}:{r.get('actual_method')}:{r.get('actual_round')}"
            for r in f_rows
        )
        picks_sig = sorted(
            f"{r.get('username')}:{r.get('fight_id')}:{r.get('league_code')}:{r.get('pick_winner')}:{r.get('pick_method')}:{r.get('pick_round')}"
            for r in p_rows
            if (r.get("league_code") or "GLOBAL").strip().upper() == tv_lg or tv_lg == "GLOBAL"
        )
        raw = "|".join(finished_sig) + "||" + "|".join(picks_sig)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    except Exception:
        return ""

if public_choice == "tv":
    tv_lg = qp_league if (qp_league and qp_league in all_leagues) else "GLOBAL"
    tv_info = all_leagues.get(tv_lg, {})
    tv_prize, tv_logo, tv_spon, tv_slogo, tv_extra_sp, tv_hof = unpack_league_branding(tv_info.get("prize_note", ""))
    tv_inv_code = tv_info.get("invite_code", "") if tv_lg != "GLOBAL" else ""
    tv_join_url = build_local_invite_link(tv_lg, tv_inv_code) if (tv_lg != "GLOBAL" and tv_inv_code) else APP_SHARE_URL
    top_bar1, top_bar2 = st.columns([4, 1])
    top_bar1.markdown(f"<h1 style='margin:0; font-family:Cinzel,serif; color:#e5c158;'>📺 LIVE FIGHT NIGHT — {tv_lg if tv_lg != 'GLOBAL' else 'MAIN PRO PREDICTOR'}</h1>", unsafe_allow_html=True)
    if top_bar2.button("✖ Exit TV Mode", use_container_width=True, key="exit_tv_btn"):
        st.query_params.clear(); st.rerun()
    if "tv_last_sig" not in st.session_state: st.session_state["tv_last_sig"] = get_tv_state_signature(tv_lg)
    if "tv_tick" not in st.session_state: st.session_state["tv_tick"] = 0

    @st.fragment(run_every=8)
    def render_tv_live_board():
        st.session_state["tv_tick"] += 1
        tick = st.session_state["tv_tick"]
        latest_sig = get_tv_state_signature(tv_lg)
        if latest_sig and latest_sig != st.session_state.get("tv_last_sig"):
            st.session_state["tv_last_sig"] = latest_sig; clear_db_cache(); st.rerun()
        sel_toks = [x.strip() for x in (tv_info.get("selected_fights") or "").split(",") if x.strip()]
        c_ids = {x for x in sel_toks if not x.startswith("DATE:")}; s_dts = {x.replace("DATE:", "", 1) for x in sel_toks if x.startswith("DATE:")}
        tv_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"] if tv_lg == "GLOBAL" else [f for f in all_fights if ((f.get("league_scope") or "").upper() == tv_lg or f["id"] in c_ids or ((f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and get_tiered_date_bucket(f.get("lock_time"))[0] in s_dts))]
        next_bouts = [f for f in tv_fights if (f.get("status") or "").upper() == "OPEN"]
        if next_bouts:
            nb = next_bouts[0]; live_tag = "🔴 RINGWALK / IN PLAY" if is_locked(nb.get("lock_time")) else "🥊 NEXT BOUT UP"
            x2_t = " 🔥 2X POINTS" if is_double_points_fight(nb) else ""
            st.markdown(f"<div style='background:linear-gradient(90deg,#7f1d1d,#1e1b18); border:1px solid #d4af37; border-radius:10px; padding:8px 16px; margin-bottom:10px; font-size:17px; font-weight:800; color:#ffffff;'><span style='color:#fde68a; margin-right:10px;'>{live_tag}:</span> {nb['fighter_a']} VS {nb['fighter_b']}{x2_t} <span style='color:#cbd5e1; font-size:14px; font-weight:600; margin-left:10px;'>• {format_fight_times(nb.get('lock_time'))}</span></div>", unsafe_allow_html=True)
        if tv_hof: st.markdown(f"<div class='hof-strip' style='font-size:16px;'>🏅 <strong>CLUB HALL OF FAME:</strong> {tv_hof}</div>", unsafe_allow_html=True)
        all_tv_sp = get_all_sponsors_for_league(tv_spon, tv_slogo, tv_extra_sp)
        if all_tv_sp:
            slot = all_tv_sp[tick % len(all_tv_sp)]
            sp_img = f"<img src='data:image/png;base64,{slot['logo']}' style='height:62px; width:auto; border-radius:8px;'/>" if slot.get("logo") else ""
            st.markdown(f"<div class='sponsor-card' style='padding:14px 18px;'>{sp_img}<div><div style='font-size:13px; color:#e5c158; font-weight:800; letter-spacing:1px;'>🤝 OFFICIAL EVENT SPONSOR ({(tick % len(all_tv_sp))+1}/{len(all_tv_sp)})</div><div style='font-size:22px; color:#ffffff; font-weight:800;'>{slot.get('text') or tv_lg}</div></div></div>", unsafe_allow_html=True)
        tv_board = {m: {"Player": m, "Winners": 0, "Exact Calls": 0, "Total Points": 0} for m in (get_league_roster(tv_lg, all_leagues, all_picks) if tv_lg != "GLOBAL" else [])}
        for p in all_picks:
            p_lg, f_obj = (p.get("league_code") or "GLOBAL").strip().upper(), fight_lookup.get(p["fight_id"], {})
            if p_lg != tv_lg and not (tv_lg == "GLOBAL" and (f_obj.get("league_scope") or "GLOBAL").strip().upper() == "GLOBAL"): continue
            ek = next((k for k in tv_board if k.lower() == p["username"].lower()), p["username"]); tv_board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact Calls": 0, "Total Points": 0})
            if f_obj and (f_obj.get("status") or "").strip().upper() == "FINISHED":
                pts, ex = calculate_fight_points(p, f_obj); tv_board[ek]["Total Points"] += pts; tv_board[ek]["Exact Calls"] += (1 if ex else 0); tv_board[ek]["Winners"] += (1 if pts > 0 else 0)
        col_tbl, col_qr = st.columns([2.5, 1])
        with col_tbl:
            if tv_board:
                tv_df = pd.DataFrame(list(tv_board.values())).sort_values(by=["Total Points", "Exact Calls", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
                pages = max(1, (len(tv_df) + 9) // 10); pg = (tick // 2) % pages; start_i, end_i = pg * 10, min(len(tv_df), (pg + 1) * 10)
                if pages > 1: st.caption(f"📄 Showing Ranks **#{start_i+1}–#{end_i}** of **{len(tv_df)}** players (auto-cycling)")
                for idx in range(start_i, end_i):
                    r = tv_df.iloc[idx]; bg = "#36290d" if idx == 0 else ("#161d2e" if idx == 1 else ("#261912" if idx == 2 else "#0d1017")); bd = "#d4af37" if idx == 0 else ("#94a3b8" if idx == 1 else ("#b45309" if idx == 2 else "#1f2536"))
                    st.markdown(f"<div style='display:flex; justify-content:space-between; align-items:center; background:{bg}; border:2px solid {bd}; border-radius:12px; padding:10px 18px; margin-bottom:8px;'><div style='font-size:24px; font-weight:800; color:#ffffff;'><span style='color:#e5c158; margin-right:12px;'>#{idx+1}</span>{r['Player']} <span style='font-size:15px; color:#cbd5e1; font-weight:500; margin-left:10px;'>({r['Exact Calls']} Exact • {r['Winners']} Wins)</span></div><div style='font-size:28px; font-weight:900; color:#e5c158;'>{r['Total Points']} <span style='font-size:14px;'>PTS</span></div></div>", unsafe_allow_html=True)
            else: st.info("Waiting for first players to lock in picks...")
        with col_qr:
            st.image(generate_qr_png_bytes(tv_join_url, tv_logo), caption="SCAN TO JOIN FREE", use_container_width=True)
            if tv_lg != "GLOBAL" and tv_inv_code: st.markdown(f"<div style='text-align:center; background:#0d1017; border:1px solid #d4af37; border-radius:10px; padding:10px;'><div style='color:#9ca3af; font-size:12px;'>LEAGUE CODE</div><div style='color:#e5c158; font-size:22px; font-weight:800;'>{tv_inv_code}</div></div>", unsafe_allow_html=True)
            if tv_prize: st.info(f"🏆 **Prize:** {tv_prize}")
        st.caption(f"🔄 Live Venue Display • Auto-updates every 8s • Last sync {datetime.now(ZoneInfo('Europe/London')).strftime('%H:%M:%S')} UK")

    render_tv_live_board()
    st.stop()

qp_host = qp.get("host", "").strip()
qp_key = qp.get("key", "").strip()
if qp_league and qp_host and qp_key and qp_league in all_leagues and not st.session_state.get("profile_confirmed"):
    _, host_pins = find_existing_nickname(qp_host, all_picks, all_leagues)
    if host_pins and check_pw(qp_key, host_pins):
        st.session_state["active_user"] = qp_host
        st.session_state["active_pw"] = qp_key
        st.session_state["active_league"] = qp_league
        st.session_state["active_invite"] = all_leagues[qp_league].get("invite_code", "")
        st.session_state["my_picks_active_lg"] = qp_league
        st.session_state["profile_confirmed"] = True
        st.session_state["next_page"] = "📋 My Current Picks"
        st.query_params.clear()
        st.rerun()

invited_league_obj = all_leagues.get(qp_league) if (qp_league and qp_league != "GLOBAL" and qp_league in all_leagues and qp_code == all_leagues[qp_league].get("invite_code", "").upper()) else None
if invited_league_obj and not st.session_state.get("profile_confirmed"):
    st.session_state["active_league"], st.session_state["active_invite"] = qp_league, qp_code

is_logged_in = bool(st.session_state.get("profile_confirmed") and st.session_state.get("active_user"))
is_admin_view = bool(st.session_state.get("admin_mode_open"))

hero_logo_b64 = get_default_brand_logo_b64()
st.markdown(f"""<div class="hero-banner"><img src="data:image/png;base64,{hero_logo_b64}" class="hero-logo" alt="Ringside Predictor Logo"/><div class="hero-text"><h1>RINGSIDE <span>PREDICTOR</span></h1><p>Win <strong>+5</strong> • Method <strong>+3</strong> • Round Band <strong>+5</strong> • <strong>🔥 2X Main Events</strong></p><span class="hero-badge-red">100% FREE ENTRY</span><span class="hero-badge">🏠 PRIVATE CLUB & PUB LEAGUES</span><span class="hero-badge">📺 VENUE TV MODE</span></div></div>""", unsafe_allow_html=True)
with st.expander("📖 How to Play, Points & Private Club Leagues", expanded=False):
    st.markdown("1. **Create a Free Account** below (Nickname + Password) or **Log In**.\n2. **Tap Your Picks:** **+5 pts** Winner • **+3 pts** Method (KO/TKO or Decision) • **+5 pts** KO Round Band (**Early 1–4**, **Mid 5–8**, **Late 9–12**) • **15 pts** Exact Draw • **🔥 2X Main Events** score double!\n3. **Private Club & Pub Leagues:** Host a free predictor with your **Club Logo**, **Up to 3 Local Sponsors**, **Live Venue TV Display**, **Printable A4 QR Poster**, and **Sunday Morning Winner Podium Graphic**.")

if not is_logged_in and not is_admin_view and public_choice != "leaderboard":
    if invited_league_obj:
        host_name = invited_league_obj.get("creator_username", "the Host")
        inv_prize, inv_logo, inv_spon, inv_slogo, inv_ex_sp, inv_hof = unpack_league_branding(invited_league_obj.get("prize_note", ""))
        if inv_logo:
            try: st.image(io.BytesIO(base64.b64decode(inv_logo)), width=64)
            except Exception: pass
        prize_sub = f"<p style='margin:6px 0 0 0; color:#e5c158;'>🏆 <strong>Group Prize:</strong> {inv_prize} <em>(Handled offline by host)</em></p>" if inv_prize else ""
        st.markdown(f"<div class='invite-hero'><h3 style='margin:0 0 6px 0; color:#4ade80;'>🎟️ You've Been Invited to: {qp_league}</h3><p style='margin:0; color:#e2e8f0;'>Hosted by <strong>{host_name}</strong> • Create a new account or log in below to enter</p>{prize_sub}</div>", unsafe_allow_html=True)
        if inv_spon or inv_slogo or inv_ex_sp or inv_hof:
            render_branded_league_header(qp_league, "", "", inv_spon, inv_slogo, inv_ex_sp, inv_hof)
        with st.container(border=True):
            st.markdown(f"#### ⚡ 5-Second Venue Quick-Join ({qp_league})")
            with st.form("qr_quick_join_form"):
                q1, q2, q3 = st.columns([2, 1.3, 1.3])
                qj_user = q1.text_input("Your Nickname", placeholder="e.g. DaveWitham").strip()
                qj_pin = q2.text_input("4-Digit PIN", type="password", max_chars=8, placeholder="e.g. 1234").strip()
                if q3.form_submit_button("🥊 Enter Now", type="primary", use_container_width=True):
                    t_u, s_pins = find_existing_nickname(qj_user, all_picks, all_leagues)
                    if not is_clean_name(qj_user): st.error("⚠️ Use 3–20 clean characters.")
                    elif len(qj_pin) < 4: st.error("⚠️ Enter at least a 4-digit PIN.")
                    elif t_u and not check_pw(qj_pin, s_pins): st.error(f"🔒 **{t_u}** is taken — use your PIN or a new nickname.")
                    else:
                        final_u = t_u or qj_user; p_pin = pack_pin_and_recovery(qj_pin)
                        record_league_member(qp_league, final_u, all_leagues, p_pin)
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = final_u, qj_pin, qp_league, qp_code, True; st.rerun()

    auth_tab_new, auth_tab_login, auth_tab_help = st.tabs(["🆕 Create Account", "🔓 Log In", "🔑 Help"])
    with auth_tab_new:
        st.subheader("Create Your Free Player Account")
        new_mode_opts = ["🌍 Main Pro Fight Predictor", "🏠 Join a Local Predictor", "➕ Create Local Predictor"]
        new_mode = st.segmented_control("Where do you want to start?", new_mode_opts, default=(new_mode_opts[1] if invited_league_obj else new_mode_opts[0]), key="reg_mode_seg") or new_mode_opts[0]
        reg_logo_up, reg_slogo_up = None, None
        if new_mode.startswith("➕"):
            lu1, lu2 = st.columns(2)
            reg_logo_up = lu1.file_uploader("🖼️ Club / Brand Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key="reg_lg_logo")
            reg_slogo_up = lu2.file_uploader("🤝 Local Sponsor Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key="reg_lg_slogo")
            if reg_logo_up: lu1.image(reg_logo_up, width=64, caption="Club Logo ✅")
            if reg_slogo_up: lu2.image(reg_slogo_up, width=64, caption="Sponsor Logo ✅")
        with st.form("create_new_account_form"):
            n1, n2, n3 = st.columns([1.6, 1.4, 1.5])
            reg_user = n1.text_input("Choose a Unique Nickname", placeholder="e.g. RingKing99").strip()
            reg_pw = n2.text_input("Create Password (6+ chars)", type="password", placeholder="Min 6 characters").strip()
            reg_rec = n3.text_input("Recovery Word (Optional)", placeholder="e.g. favourite boxer / pet").strip()
            reg_lg, reg_code, reg_prize, reg_spon = "GLOBAL", "", "", ""
            if new_mode.startswith("🏠"):
                rl1, rl2 = st.columns(2)
                reg_lg = rl1.text_input("Local Predictor Name", value=(qp_league if qp_league != "GLOBAL" else ""), placeholder="e.g. ESSEXBOXING").strip().upper()
                reg_code = rl2.text_input("Invite Password (Given by Host)", value=qp_code, placeholder="e.g. BOX-A1B2C3").strip().upper()
            elif new_mode.startswith("➕"):
                rc1, rc2 = st.columns(2)
                reg_lg = rc1.text_input("New Local Predictor Name", placeholder="e.g. REDLIONPUB or YORKHALL").strip().upper()
                reg_prize = rc2.text_input("🏆 Offline Prize Note (Optional)", placeholder="e.g. £20 Bar Tab • Handled offline by host").strip()
                reg_spon = st.text_input("🤝 Local Sponsor Name & 1-Line Promo Shoutout (Optional)", placeholder="e.g. Sponsored by Smith & Co Scaffolding — Ringside Banners & Posters").strip()
            reg_btn = st.form_submit_button("🥊 Create Account & Enter Fight Card", type="primary", use_container_width=True)


        if reg_btn:
            taken_name, _ = find_existing_nickname(reg_user, all_picks, all_leagues)
            packed_reg = pack_pin_and_recovery(reg_pw, reg_rec)
            if not is_clean_name(reg_user): st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
            elif taken_name: st.error(f"🔒 Nickname **{taken_name}** is already registered! Switch to the **🔓 Log In** tab if it's yours, or pick another nickname.")
            elif len(reg_pw) < 6: st.error("⚠️ Password must be at least **6 characters** long.")
            elif new_mode.startswith("🏠"):
                lg_obj = all_leagues.get(reg_lg)
                if not reg_lg or not lg_obj: st.error(f"⚠️ Local Predictor **{reg_lg}** was not found.")
                elif reg_code != lg_obj["invite_code"].upper(): st.error(f"🔒 Incorrect Invite Password for **{reg_lg}**!")
                else:
                    record_league_member(reg_lg, reg_user, all_leagues, packed_reg)
                    send_admin_alert_email(f"🥊 New Account: {reg_user} ({reg_lg})", f"New player '{reg_user}' registered and joined '{reg_lg}'.")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_rec"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = reg_user, reg_pw, reg_rec, reg_lg, lg_obj["invite_code"], True
                    st.rerun()
            elif new_mode.startswith("➕"):
                if not is_clean_name(reg_lg) or reg_lg == "GLOBAL": st.error("⚠️ Local Predictor Name must be 3–20 clean characters (and cannot be 'GLOBAL').")
                elif reg_lg in all_leagues: st.error(f"⚠️ The name **{reg_lg}** is already taken!")
                elif supabase:
                    new_c = generate_invite_code()
                    clean_p = reg_prize[:80] if (reg_prize and is_clean_text(reg_prize, max_len=80)) else ""
                    clean_sp = reg_spon[:90] if (reg_spon and is_clean_text(reg_spon, max_len=90)) else ""
                    packed_brand = pack_league_branding(clean_p, encode_logo_to_b64(reg_logo_up), clean_sp, encode_logo_to_b64(reg_slogo_up))
                    supabase.table("leagues").insert({"league_name": reg_lg, "invite_code": new_c, "creator_username": reg_user, "selected_fights": "", "prize_note": packed_brand, "members": f"AUTH:{reg_user}:{packed_reg}"}).execute()
                    clear_db_cache(); send_admin_alert_email(f"🏠 New Account & League: {reg_lg} by {reg_user}", f"New player '{reg_user}' created Local Predictor '{reg_lg}' (Code: {new_c}).")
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
            canonical_u, saved_pins = find_existing_nickname(log_user, all_picks, all_leagues)
            if not canonical_u: st.error("⚠️ Nickname not found. Check spelling or use the **🆕 Create Account** tab.")
            elif not log_pw or not check_pw(log_pw, saved_pins): st.error("🔒 Incorrect password for this nickname.")
            else:
                existing_rec = next((unpack_pin_and_recovery(x)[1] for x in (saved_pins or []) if unpack_pin_and_recovery(x)[1]), "")
                upgraded_pin = f"{hash_pw(log_pw)}|{existing_rec}" if existing_rec else hash_pw(log_pw)
                if not saved_pins or all(unpack_pin_and_recovery(x)[0] != hash_pw(log_pw) for x in saved_pins):
                    update_user_credentials_everywhere(canonical_u, upgraded_pin, all_leagues)
                if invited_league_obj: record_league_member(qp_league, canonical_u, all_leagues, upgraded_pin)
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
                if matches: st.success("Matching nicknames: " + ", ".join(f"**{m}**" for m in matches[:15]))
                else: st.info("No matching nicknames found yet.")

        with t_reset:
            with st.form("self_reset_pw_form"):
                r1, r2 = st.columns(2); rst_user, rst_proof = r1.text_input("Your Exact Nickname").strip(), r2.text_input("Your Personal Recovery Word", type="password").strip()
                r3, r4 = st.columns(2); rst_new_pw, rst_new_rec = r3.text_input("New Personal Password (6+ chars)", type="password").strip(), r4.text_input("New Recovery Word (Optional)").strip()
                if st.form_submit_button("Reset Password Now", type="primary"):
                    canon_rst, all_pins = find_existing_nickname(rst_user, all_picks, all_leagues)
                    if not canon_rst or not all_pins: st.error("⚠️ Nickname not found — email admin to reset.")
                    elif len(rst_new_pw) < 6: st.error("⚠️ New password must be 6+ characters.")
                    elif not has_recovery_set(all_pins): st.error("🔒 No Recovery Word set. Email **freeboxingfightnightpredictor@gmail.com** to request a reset.")
                    elif not check_recovery_word(rst_proof, all_pins): st.error("🔒 Incorrect Recovery Word.")
                    elif supabase:
                        old_rec = next((unpack_pin_and_recovery(x)[1] for x in all_pins if unpack_pin_and_recovery(x)[1]), "")
                        new_p = pack_pin_and_recovery(rst_new_pw, rst_new_rec) if rst_new_rec else f"{hash_pw(rst_new_pw)}|{old_rec}"
                        update_user_credentials_everywhere(canon_rst, new_p, all_leagues)
                        st.success("✅ Password updated across all your leagues! Go to the **🔓 Log In** tab to sign in.")
    render_concierge_setup_box(key_prefix="front_door", show_banner_above=True)
    st.divider()
    g_c1, g_c2 = st.columns([3, 1])
    if g_c1.button("🏆 View Public Leaderboard Without Logging In", use_container_width=True, key="guest_lb_btn"):
        st.query_params["view"] = "leaderboard"; st.session_state["current_page"] = "🏆 Leaderboard"; st.rerun()
    if g_c2.button("🔐 Promoter Admin", use_container_width=True, key="front_admin_btn"):
        st.session_state["admin_mode_open"] = True; st.session_state["current_page"] = "🔐 Promoter Admin"; st.rerun()
    render_tip_and_footer()
    components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');if(!i.dataset.kb){i.dataset.kb='1';i.addEventListener('focus',()=>i.blur());}});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
    st.stop()

nav_options = ["🥊 Make Fight Picks", "📋 My Current Picks", "🏆 Leaderboard"] + (["🔐 Promoter Admin"] if is_admin_view else [])
if "next_page" in st.session_state: st.session_state["current_page"] = st.session_state.pop("next_page")
if is_admin_view and not is_logged_in and "current_page" not in st.session_state: st.session_state["current_page"] = "🔐 Promoter Admin"
if "current_page" not in st.session_state or st.session_state["current_page"] not in nav_options:
    st.session_state["current_page"] = "🔐 Promoter Admin" if is_admin_view else ("🏆 Leaderboard" if (public_choice == "leaderboard" and not is_logged_in) else "🥊 Make Fight Picks")
if not is_logged_in and (public_choice == "leaderboard" or is_admin_view):
    if st.button("← Back to Log In / Create Account", type="primary", key="back_to_auth_btn"):
        st.session_state["admin_mode_open"] = False; st.query_params.clear(); st.rerun()
selected_page = st.radio("Navigation", nav_options, key="current_page", horizontal=True, label_visibility="collapsed")
st.divider()


if selected_page == "🥊 Make Fight Picks":
    if not is_logged_in: st.query_params.clear(); st.rerun()
    username = st.session_state["active_user"]
    user_pw_packed = pack_pin_and_recovery(st.session_state["active_pw"], st.session_state.get("active_rec", ""))
    existing_user_rows = [p for p in all_picks if p["username"].lower() == username.lower()]
    if existing_user_rows and not st.session_state.get("active_rec"):
        _, ex_rec = unpack_pin_and_recovery(existing_user_rows[0].get("pin", ""))
        if ex_rec: user_pw_packed = f"{hash_pw(st.session_state['active_pw'])}|{ex_rec}"
    user_lgs = get_user_local_leagues(username, all_picks, all_leagues)
    league_code = st.session_state.get("active_league", "GLOBAL")
    if user_lgs:
        sw_codes = ["GLOBAL"] + user_lgs + ([league_code] if league_code not in (["GLOBAL"] + user_lgs) else [])
        sw_labels = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in sw_codes]
        cur_lbl = "🌍 Main Pro" if league_code == "GLOBAL" else f"🏠 {league_code}"
        picked_lbl = st.pills("🎯 Active Predictor (Tap to Switch):", sw_labels, default=cur_lbl, key="picks_top_lg_pills")
        if picked_lbl and picked_lbl != cur_lbl:
            new_lg = "GLOBAL" if picked_lbl == "🌍 Main Pro" else picked_lbl.replace("🏠 ", "").strip()
            st.session_state["active_league"], st.session_state["active_invite"] = new_lg, (all_leagues.get(new_lg, {}).get("invite_code", "") if new_lg != "GLOBAL" else ""); st.rerun()
    invite_code = all_leagues.get(league_code, {}).get("invite_code", "") if league_code != "GLOBAL" else ""
    league_info = all_leagues.get(league_code, {})
    lg_prize, lg_logo, lg_spon, lg_slogo, lg_ex_sp, lg_hof = unpack_league_branding(league_info.get("prize_note", ""))
    bar_l, bar_r = st.columns([3.5, 1])
    if league_code == "GLOBAL": bar_l.info(f"🌍 **Main Pro Fight Predictor** | Player: **{username}**")
    else: bar_l.success(f"🏠 **Local Predictor: {league_code}** ({len(get_league_roster(league_code, all_leagues, all_picks))} players) | Player: **{username}**")
    if bar_r.button("🚪 Log Out", use_container_width=True, key="switch_pred_btn"): st.session_state["profile_confirmed"] = False; st.rerun()
    if league_code != "GLOBAL":
        if lg_logo or lg_prize or lg_spon or lg_slogo or lg_ex_sp or lg_hof:
            render_branded_league_header(league_code, lg_prize, lg_logo, lg_spon, lg_slogo, lg_ex_sp, lg_hof)
        roster = get_league_roster(league_code, all_leagues, all_picks)
        picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").strip().upper() == league_code}
        unpicked_members = [m for m in roster if m.lower() not in picked_u]
        with st.expander(f"👥 League Roster — Who's In {league_code} ({len(roster)} Players)", expanded=False):
            st.markdown(" &nbsp;•&nbsp; ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
            st.caption("✅ = Picks Locked In  |  ⏳ = Joined (Picks Pending)")
        if invite_code and unpicked_members:
            render_unpicked_reminder_box(league_code, invite_code, unpicked_members, key_prefix="picks_roster")
        if invite_code:
            with st.expander(f"📲 Invite Friends & TV Display Link for {league_code} (QR Card, Sponsor A4 Poster, WhatsApp & Social)", expanded=False):
                render_local_invite_kit(league_code, invite_code, key_suffix="picks_page", prize_note=lg_prize, logo_b64=lg_logo, spon_txt=lg_spon, slogo_b64=lg_slogo, extra_sponsors=lg_ex_sp)


    if league_code == "GLOBAL":
        pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
        all_available_fights = [f for f in pro_fights if f["status"] in ["FINISHED", "CANCELLED"]] + [f for f in pro_fights if f["status"] == "OPEN" and not is_locked(f["lock_time"])]
    else:
        sel_tokens = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
        chosen_pro_ids = {x for x in sel_tokens if not x.startswith("DATE:")}
        synced_dates = {x.replace("DATE:", "", 1) for x in sel_tokens if x.startswith("DATE:")}
        all_available_fights = [f for f in all_fights if ((f.get("league_scope") or "").upper() == league_code or f["id"] in chosen_pro_ids or ((f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and get_tiered_date_bucket(f.get("lock_time"))[0] in synced_dates))]

    if not all_available_fights:
        st.info("No fights on this card yet — build your card or auto-sync a Pro Fight Night date on **My Current Picks** (if hosting)!")
    else:
        user_picks = {p["fight_id"]: p for p in existing_user_rows if (p.get("league_code") or "GLOBAL").strip().upper() == league_code}
        global_picks_map = {p["fight_id"]: p for p in existing_user_rows if (p.get("league_code") or "GLOBAL").strip().upper() == "GLOBAL"}
        if league_code != "GLOBAL":
            copyable = [gp for fid, gp in global_picks_map.items() if fid in {x["id"] for x in all_available_fights if x["status"] == "OPEN" and not is_locked(x["lock_time"])} and fid not in user_picks]
            if copyable and st.button(f"📋 Copy My {len(copyable)} Main Pro Pick(s) Into {league_code}", use_container_width=True, key=f"copy_glob_{league_code}"):
                for gp in copyable:
                    f_ref = fight_lookup[gp["fight_id"]]
                    st.session_state[f"seg_w_{league_code}_{gp['fight_id']}"] = f"🟥 {gp['pick_winner']}" if gp["pick_winner"] == f_ref["fighter_a"] else (f"🟦 {gp['pick_winner']}" if gp["pick_winner"] == f_ref["fighter_b"] else "🤝 Draw")
                    if gp.get("pick_method") in ["KO/TKO", "Decision"]: st.session_state[f"seg_m_{league_code}_{gp['fight_id']}"] = "💥 KO/TKO (+3 pts)" if gp["pick_method"] == "KO/TKO" else "📋 Decision (+3 pts)"
                    gc = round_num_to_group_code(gp.get("pick_round"))
                    if gc: st.session_state[f"pil_rg_{league_code}_{gp['fight_id']}"] = f"{'⚡' if gc == 2 else ('🔥' if gc == 6 else '🏁')} {ROUND_GROUP_MAP[gc]}"
                st.rerun()
        date_groups = {}
        for item in all_available_fights:
            b_key, b_lbl, _ = get_tiered_date_bucket(item.get("lock_time"))
            date_groups.setdefault(b_key, {"label": b_lbl, "fights": []})["fights"].append(item)
        sorted_d_keys = sorted(date_groups.keys(), key=lambda k: (0 if k.startswith("Y-") else (1 if k.startswith("M-") else 2), k))
        today_d_key = f"D-{datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')}"
        unpicked_d_key = next((k for k in sorted_d_keys if any(x["status"] == "OPEN" and not is_locked(x["lock_time"]) and x["id"] not in user_picks for x in date_groups[k]["fights"])), None)
        default_d_key = unpicked_d_key or next((k for k in sorted_d_keys if k.startswith("D-") and k >= today_d_key), sorted_d_keys[-1])
        date_options, key_by_option = [], {}
        for dk in sorted_d_keys:
            grp = date_groups[dk]
            u_cnt = sum(1 for x in grp["fights"] if x["status"] == "OPEN" and not is_locked(x["lock_time"]) and x["id"] not in user_picks)
            opt_str = f"{grp['label']} ({len(grp['fights'])}{' • 🆕' + str(u_cnt) if u_cnt > 0 else ' • ✅'})"
            date_options.append(opt_str); key_by_option[opt_str] = dk
        all_opt = f"🗓️ All ({len(all_available_fights)})"; date_options.append(all_opt); key_by_option[all_opt] = "ALL"
        jump_dk = st.session_state.pop("jump_date_bucket", None)
        target_dk = jump_dk if (jump_dk and jump_dk in date_groups) else default_d_key
        def_opt = next((o for o in date_options if key_by_option[o] == target_dk), date_options[0])
        if jump_dk: st.session_state[f"date_pills_{league_code}"] = def_opt
        chosen_date_opt = st.pills("📅 Tap Fight Night Date / Archive:", date_options, default=def_opt, key=f"date_pills_{league_code}") or def_opt
        visible_fights = all_available_fights if key_by_option[chosen_date_opt] == "ALL" else date_groups[key_by_option[chosen_date_opt]]["fights"]
        edit_focus_id = st.session_state.pop("edit_target_fight", None)

        rows_to_save = []
        open_visible = [vf for vf in visible_fights if vf["status"] == "OPEN" and not is_locked(vf["lock_time"])]
        h1, h2, h3, h4 = st.columns([2.1, 1.3, 1.1, 1.1])
        h1.subheader("Tap Your Winners")
        f_view = h2.segmented_control("Show:", ["All", "🆕 Unpicked"], default="All", key=f"fview_{league_code}", label_visibility="collapsed") or "All"
        if h3.button("🎲 Randomise", use_container_width=True, key=f"rnd_all_{league_code}"):
            for vf in open_visible:
                st.session_state[f"seg_w_{league_code}_{vf['id']}"] = random.choice([f"🟥 {vf['fighter_a']}", f"🟦 {vf['fighter_b']}"])
                st.session_state[f"seg_m_{league_code}_{vf['id']}"] = random.choice(["💥 KO/TKO (+3 pts)", "📋 Decision (+3 pts)"])
                st.session_state[f"pil_rg_{league_code}_{vf['id']}"] = random.choice(ROUND_GROUP_PILLS)
            st.rerun()
        if h4.button("🧹 Clear", use_container_width=True, key=f"clr_all_{league_code}"):
            for vf in open_visible:
                if vf["id"] not in user_picks: st.session_state[f"seg_w_{league_code}_{vf['id']}"] = None
            st.rerun()
        done_cnt = sum(1 for vf in open_visible if st.session_state.get(f"seg_w_{league_code}_{vf['id']}") is not None or vf["id"] in user_picks) if open_visible else 0
        if open_visible: st.progress(min(1.0, done_cnt / len(open_visible)), text=f"📊 **{league_code} Card Progress:** **{done_cnt} of {len(open_visible)}** open bouts picked")
        shown_fights = [vf for vf in visible_fights if vf["id"] not in user_picks and vf["status"] == "OPEN" and not is_locked(vf["lock_time"])] if f_view.startswith("🆕") else visible_fights
        if f_view.startswith("🆕") and not shown_fights:
            st.success("🎉 **All open bouts on this date are already picked!** Tap **All** above if you want to review or edit any pick.")
        for f in shown_fights:
            locked, existing = (f["status"] != "OPEN" or is_locked(f["lock_time"])), user_picks.get(f["id"], {})
            with st.container(border=True):
                if edit_focus_id and f["id"] == edit_focus_id:
                    st.info("✏️ **Editing This Pick** — Tap a new winner, method, or round band below, then tap **🔒 Lock In** at the bottom!")
                tb1, tb2 = st.columns([3, 1.3])
                tb1.caption(f"🏟️ {f['event_name']} • Ringwalk: **{format_fight_times(f['lock_time'])}**")
                u_pill = "<span class='badge-pill' style='background:#3b240b; color:#f3d98b; border:1px solid #d4af37; margin-right:6px;'>🆕 UNPICKED</span>" if (not locked and not existing) else ""
                tb2.markdown(f"<div style='text-align:right;'>{u_pill}{get_countdown_badge(f['lock_time'], f['status'])}</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='margin:4px 0 6px 0; font-size:21px; font-weight:800; line-height:1.25;'><span style='background:#7f1d1d; color:#fecdd3; border:1px solid #f43f5e; padding:2px 7px; border-radius:5px; font-size:10.5px; vertical-align:middle;'>RED</span> {f['fighter_a']} <span style='color:#e5c158; font-size:14px; margin:0 6px;'>VS</span> <span style='background:#1e3a8a; color:#93c5fd; border:1px solid #3b82f6; padding:2px 7px; border-radius:5px; font-size:10.5px; vertical-align:middle;'>BLUE</span> {f['fighter_b']}</div>", unsafe_allow_html=True)
                raw_w_cls = (f.get("weight_class") or "").strip()
                clean_w_cls = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", raw_w_cls, flags=re.IGNORECASE).strip()
                t_inf = clean_title_text(f.get("title_info"))
                is_2x = is_double_points_fight(f)
                if clean_w_cls or t_inf or is_2x:
                    x2_badge = "<span class='badge-pill' style='background:#7f1d1d; color:#fde68a; border:1px solid #d4af37; margin-right:6px;'>🔥 2X MAIN EVENT</span>" if is_2x else ""
                    w_badge = f"<span class='badge-pill' style='background:#121621; color:#e2e8f0; border:1px solid #262d40; margin-right:6px;'>⚖️ {clean_w_cls}</span>" if clean_w_cls else ""
                    t_badge = f"<span class='badge-pill' style='background:#291f0d; color:#f3d98b; border:1px solid #d4af37;'>🏆 {t_inf}</span>" if t_inf else ""
                    st.markdown(f"<div style='margin-bottom:6px;'>{x2_badge}{w_badge}{t_badge}</div>", unsafe_allow_html=True)
                if league_code != "GLOBAL" and f["id"] in global_picks_map:
                    gp = global_picks_map[f["id"]]; st.caption(f"🌍 Main Pro Pick: **{gp['pick_winner']}** ({gp.get('pick_method', '')})")
                render_odds_and_crowd(f, all_picks)

                if locked:
                    pts = calculate_fight_points(existing, f)[0] if existing else 0
                    if existing:
                        m_txt = f" via {existing['pick_method']}" if existing.get("pick_method") not in [None, "Winner", "Winner Only"] else ""
                        rd_txt = f" ({format_round_group_label(existing['pick_round'])})" if existing.get("pick_method") == "KO/TKO" and existing.get("pick_round") else ""
                        st.write(f"Your {league_code} Pick: **{existing['pick_winner']}{m_txt}{rd_txt}**")
                    else: st.write(f"No pick submitted for {league_code} before ringwalk.")
                    if f["status"] == "CANCELLED": st.info("🚫 **Fight Cancelled / Void** (0 pts)")
                    elif f["status"] == "FINISHED":
                        act_m = f.get("actual_method", "Official Result")
                        m_res = f"by {act_m}" if act_m in ["KO/TKO", "Decision"] else ""
                        r_res = f"Rd {f['actual_round']}" if act_m == "KO/TKO" and f.get("actual_round") else ""
                        st.success(f"Official Result: **{f['actual_winner']} {m_res} {r_res}** | You scored **+{pts} pts**")
                    else: st.warning("🔒 Ringwalk reached — picks locked!")
                else:
                    opt_a, opt_d, opt_b = f"🟥 {f['fighter_a']}", "🤝 Draw", f"🟦 {f['fighter_b']}"
                    w_pills = [opt_a, opt_d, opt_b]; ex_w = existing.get("pick_winner", "")
                    def_w = opt_a if ex_w == f["fighter_a"] else (opt_b if ex_w == f["fighter_b"] else (opt_d if ex_w == "Draw" else None))
                    sel_w_pill = st.segmented_control("1️⃣ Tap Winner (+5 pts):", w_pills, default=def_w, key=f"seg_w_{league_code}_{f['id']}")
                    if sel_w_pill:
                        pick_w = "Draw" if sel_w_pill == opt_d else (f["fighter_a"] if sel_w_pill == opt_a else f["fighter_b"])
                        if pick_w == "Draw": pick_m, pick_r = "Draw", None; st.caption("🤝 **Draw selected** (15 pts if exact!)")
                        else:
                            m_pills = ["💥 KO/TKO (+3 pts)", "📋 Decision (+3 pts)"]
                            def_m = m_pills[1] if existing.get("pick_method") == "Decision" else m_pills[0]
                            sel_m_pill = st.segmented_control("2️⃣ Tap Method:", m_pills, default=def_m, key=f"seg_m_{league_code}_{f['id']}") or def_m
                            pick_m = "Decision" if sel_m_pill.startswith("📋") else "KO/TKO"
                            if pick_m == "KO/TKO":
                                ex_gc = round_num_to_group_code(existing.get("pick_round"))
                                def_rg = f"{'⚡' if ex_gc == 2 else ('🔥' if ex_gc == 6 else '🏁')} {ROUND_GROUP_MAP[ex_gc]}" if ex_gc in ROUND_GROUP_MAP else ROUND_GROUP_PILLS[1]
                                sel_rg = st.segmented_control("3️⃣ Tap Stoppage Round Band (+5 pts):", ROUND_GROUP_PILLS, default=def_rg, key=f"pil_rg_{league_code}_{f['id']}") or def_rg
                                pick_r = 2 if sel_rg.startswith("⚡") else (6 if sel_rg.startswith("🔥") else 10)
                            else: pick_r = None
                        rows_to_save.append({"username": username, "pin": user_pw_packed, "league_code": league_code, "league_pin": invite_code, "fight_id": f["id"], "pick_winner": pick_w, "pick_method": pick_m, "pick_round": pick_r})
        unpicked_cnt = max(0, len(open_visible) - done_cnt)
        if unpicked_cnt > 0: st.warning(f"🆕 **{unpicked_cnt} unpicked bout(s) remaining on this date!** Tap a fighter pill on any unpicked bout above so you don't miss out on points.")
        if open_visible and rows_to_save: st.caption(f"✅ Ready to lock in **{len(rows_to_save)}** of **{len(open_visible)}** open bouts on this card.")
        if st.button(f"🔒 Lock In My {league_code} Picks", type="primary", use_container_width=True, key="lock_in_picks_btn", disabled=(len(rows_to_save) == 0)) and supabase:
            supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id,league_code").execute()
            record_league_member(league_code, username, all_leagues, user_pw_packed); clear_db_cache()
            st.session_state["confirm_popup"] = {"player": username, "league": league_code, "invite": invite_code, "picks": rows_to_save, "logo": lg_logo}
            st.session_state["next_page"] = "📋 My Current Picks"; st.rerun()
        st.info("🔔 **Check Back Before Ringwalk:** Undercard bouts are sometimes added closer to fight night — pop back in before the first bell so you don't miss extra points!")
        render_affiliate_banner()
    if "confirm_popup" in st.session_state:
        pd_pop = st.session_state.pop("confirm_popup"); show_confirmation_modal(pd_pop["player"], pd_pop["league"], pd_pop["picks"], fight_lookup, pd_pop.get("invite", ""), pd_pop.get("logo", ""))

elif selected_page == "📋 My Current Picks":
    if not is_logged_in: st.query_params.clear(); st.rerun()
    if "confirm_popup" in st.session_state:
        pd_pop = st.session_state.pop("confirm_popup"); show_confirmation_modal(pd_pop["player"], pd_pop["league"], pd_pop["picks"], fight_lookup, pd_pop.get("invite", ""), pd_pop.get("logo", ""))
    check_user, check_pw_in = st.session_state["active_user"], st.session_state["active_pw"]
    my_rows = [p for p in all_picks if p["username"].lower() == check_user.lower()]
    user_lgs = get_user_local_leagues(check_user, all_picks, all_leagues)
    _, all_user_pins = find_existing_nickname(check_user, all_picks, all_leagues)
    if "my_picks_active_lg" not in st.session_state: st.session_state["my_picks_active_lg"] = "GLOBAL"
    active_lg = st.session_state["my_picks_active_lg"]
    opts_lg = ["GLOBAL"] + user_lgs + ([active_lg] if active_lg not in (["GLOBAL"] + user_lgs) else [])
    if len(opts_lg) > 1:
        lbl_lg = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in opts_lg]
        cur_l = "🌍 Main Pro" if active_lg == "GLOBAL" else f"🏠 {active_lg}"
        picked_l = st.pills("🏠 Switch Between Your Predictors:", lbl_lg, default=cur_l, key="user_multi_lg_pills")
        if picked_l and picked_l != cur_l:
            active_lg = "GLOBAL" if picked_l == "🌍 Main Pro" else picked_l.replace("🏠 ", "").strip()
            st.session_state["my_picks_active_lg"] = active_lg; st.rerun()
    league_info = all_leagues.get(active_lg, {}); inv = league_info.get("invite_code", ""); st.session_state["active_invite"] = inv
    act_prize, act_logo, act_spon, act_slogo, act_ex_sp, act_hof = unpack_league_branding(league_info.get("prize_note", ""))
    if st.session_state.pop("just_created_league", False) and active_lg != "GLOBAL":
        st.success(f"🎉 Your Local Predictor **{active_lg}** is live! Download your Branded A4 Poster, QR Card, or launch TV Display below:")
        render_local_invite_kit(active_lg, inv, key_suffix="just_created", prize_note=act_prize, logo_b64=act_logo, spon_txt=act_spon, slogo_b64=act_slogo, extra_sponsors=act_ex_sp); st.divider()
    with st.expander("➕ Join or Create Another Local Predictor (Without Logging Out)", expanded=False):
        j_mode = st.segmented_control("Action:", ["🏠 Join Existing League", "➕ Create New League"], default="🏠 Join Existing League", key="inapp_lg_act") or "🏠 Join Existing League"
        in_logo, in_slogo = None, None
        if j_mode.startswith("➕"):
            il1, il2 = st.columns(2)
            in_logo = il1.file_uploader("🖼️ Club / Brand Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key="inapp_lg_logo")
            in_slogo = il2.file_uploader("🤝 Local Sponsor Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key="inapp_lg_slogo")
            if in_logo: il1.image(in_logo, width=64, caption="Club Logo ✅")
            if in_slogo: il2.image(in_slogo, width=64, caption="Sponsor Logo ✅")
        with st.form("inapp_join_create_lg_form"):
            jc1, jc2 = st.columns(2); in_lg = jc1.text_input("Local Predictor Name", placeholder="e.g. REDLIONPUB").strip().upper()
            in_extra = jc2.text_input("Invite Code (if joining) or Prize Note (if creating)", placeholder="BOX-XXXXXX or £20 Bar Tab").strip()
            in_spon = st.text_input("🤝 Local Sponsor Name & 1-Line Promo Shoutout (Optional when creating)", placeholder="e.g. Sponsored by Smith & Co Scaffolding — Ringside Banners & Posters").strip()
            if st.form_submit_button("Confirm", type="primary") and supabase:
                packed_now = pack_pin_and_recovery(check_pw_in, st.session_state.get("active_rec", ""))
                if j_mode.startswith("🏠"):
                    lo = all_leagues.get(in_lg)
                    if not lo or in_extra.upper() != lo["invite_code"].upper(): st.error("🔒 Invalid League Name or Invite Code.")
                    else: record_league_member(in_lg, check_user, all_leagues, packed_now); st.session_state["my_picks_active_lg"] = in_lg; st.rerun()
                elif is_clean_name(in_lg) and in_lg != "GLOBAL" and in_lg not in all_leagues:
                    nc = generate_invite_code()
                    cp = in_extra[:80] if (in_extra and is_clean_text(in_extra, 80)) else ""
                    csp = in_spon[:90] if (in_spon and is_clean_text(in_spon, 90)) else ""
                    packed_b = pack_league_branding(cp, encode_logo_to_b64(in_logo), csp, encode_logo_to_b64(in_slogo))
                    supabase.table("leagues").insert({"league_name": in_lg, "invite_code": nc, "creator_username": check_user, "selected_fights": "", "prize_note": packed_b, "members": f"AUTH:{check_user}:{packed_now}"}).execute()
                    clear_db_cache(); st.session_state["my_picks_active_lg"], st.session_state["just_created_league"] = in_lg, True; st.rerun()
                else: st.error("⚠️ Invalid or already taken Local Predictor Name.")
    render_concierge_setup_box(key_prefix="in_app", show_banner_above=False)
    if supabase:
        exp_lbl = "🛡️ Security & Recovery Word (Configured ✅)" if has_recovery_set(all_user_pins) else "⚠️ Set a Recovery Word (Recommended in case you forget your password)"
        with st.expander(exp_lbl, expanded=False):
            with st.form("update_rec_word_form"):
                new_rec_val = st.text_input("Memorable Recovery Word / Clue", placeholder="e.g. name of your first gym or favourite fighter").strip()
                if st.form_submit_button("Save Recovery Word") and len(new_rec_val) >= 2:
                    update_user_credentials_everywhere(check_user, pack_pin_and_recovery(check_pw_in, new_rec_val), all_leagues)
                    st.session_state["active_rec"] = new_rec_val; st.success("✅ Recovery Word saved across all leagues!"); st.rerun()

    if active_lg != "GLOBAL" and league_info.get("creator_username", "").lower() == check_user.lower() and supabase:
        st.subheader(f"🛠️ Build & Manage Your Local Predictor ({active_lg})")
        roster = get_league_roster(active_lg, all_leagues, all_picks)
        picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").strip().upper() == active_lg}
        unpicked_host = [m for m in roster if m.lower() not in picked_u]
        st.success(f"👥 **Joined Players ({len(roster)}):** " + " • ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
        if inv and unpicked_host:
            render_unpicked_reminder_box(active_lg, inv, unpicked_host, key_prefix="host_dash")
        up1, up2 = st.columns(2)
        upd_logo = up1.file_uploader("🖼️ Club / Brand Logo (.png, .jpg, .webp)", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_logo_{active_lg}")
        upd_slogo = up2.file_uploader("🤝 Sponsor 1 Logo (Main Event Sponsor)", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo_{active_lg}")
        up3, up4 = st.columns(2)
        upd_slogo2 = up3.file_uploader("🤝 Sponsor 2 Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo2_{active_lg}")
        upd_slogo3 = up4.file_uploader("🤝 Sponsor 3 Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo3_{active_lg}")
        ex2_cur = act_ex_sp[0] if len(act_ex_sp) >= 1 else {"text": "", "logo": ""}
        ex3_cur = act_ex_sp[1] if len(act_ex_sp) >= 2 else {"text": "", "logo": ""}
        with st.form("edit_prize_logo_form"):
            new_prize = st.text_input("🏆 Offline Prize / Bragging Rights Note (Optional)", value=act_prize, placeholder="e.g. Winner gets a free pint • Handled offline by host").strip()
            new_hof = st.text_input("🏅 Club Hall of Fame / Past Champions Strip (Optional)", value=act_hof, placeholder="e.g. Autumn 2026 Show Champion: RingKing99 • Summer 2026: BoxQueen").strip()
            new_spon = st.text_input("🤝 Sponsor 1 Name & Promo Shoutout (Main Event Sponsor)", value=act_spon, placeholder="e.g. Smith & Co Scaffolding — Ringside Banners & Posters").strip()
            sc_a, sc_b = st.columns(2)
            new_spon2 = sc_a.text_input("🤝 Sponsor 2 Shoutout (Optional)", value=ex2_cur.get("text", ""), placeholder="e.g. The Red Lion Pub — Post-Fight Drinks").strip()
            new_spon3 = sc_b.text_input("🤝 Sponsor 3 Shoutout (Optional)", value=ex3_cur.get("text", ""), placeholder="e.g. Essex Boxing Supplies").strip()
            if st.form_submit_button("💾 Save Branding, Hall of Fame & Sponsors", use_container_width=True):
                final_logo = encode_logo_to_b64(upd_logo) if upd_logo else act_logo
                final_slogo = encode_logo_to_b64(upd_slogo) if upd_slogo else act_slogo
                final_slogo2 = encode_logo_to_b64(upd_slogo2) if upd_slogo2 else ex2_cur.get("logo", "")
                final_slogo3 = encode_logo_to_b64(upd_slogo3) if upd_slogo3 else ex3_cur.get("logo", "")
                clean_p = new_prize[:80] if is_clean_text(new_prize, 80) else ""
                clean_hf = new_hof[:110] if is_clean_text(new_hof, 110) else ""
                clean_sp = new_spon[:90] if is_clean_text(new_spon, 90) else ""
                clean_sp2 = new_spon2[:90] if is_clean_text(new_spon2, 90) else ""
                clean_sp3 = new_spon3[:90] if is_clean_text(new_spon3, 90) else ""
                extra_sp_list = [{"text": clean_sp2, "logo": final_slogo2}, {"text": clean_sp3, "logo": final_slogo3}]
                supabase.table("leagues").update({"prize_note": pack_league_branding(clean_p, final_logo, clean_sp, final_slogo, extra_sp_list, clean_hf)}).eq("league_name", active_lg).execute(); clear_db_cache(); st.rerun()
        with st.expander(f"📲 QR Card (.png), Sponsor A4 Poster (.pdf), TV Mode & Social Share for {active_lg}", expanded=True):
            render_local_invite_kit(active_lg, inv, key_suffix="host_tools", prize_note=act_prize, logo_b64=act_logo, spon_txt=act_spon, slogo_b64=act_slogo, extra_sponsors=act_ex_sp)
        b_opts = ["🌍 Pro Fights (Auto-Sync Date or Pick)", "📅 Add Single Bout or Multi-Date Schedule"]
        b_choice = st.segmented_control("Build or add more fights:", b_opts, default=b_opts[0], key="host_build_seg") or b_opts[0]
        if b_choice.startswith("🌍"):
            pro_open = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] == "OPEN"]
            cur_tokens = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
            cur_ids = {x for x in cur_tokens if not x.startswith("DATE:")}
            cur_dates = {x.replace("DATE:", "", 1) for x in cur_tokens if x.startswith("DATE:")}
            pro_dates = {}
            for pf in pro_open:
                dk, dl, _ = get_tiered_date_bucket(pf.get("lock_time"))
                if dk.startswith("D-"): pro_dates.setdefault(dk, {"label": dl, "count": 0})["count"] += 1
            with st.form("select_pro_fights_form"):
                st.markdown("**📅 Auto-Sync Full Fight Night Date(s)** *(Includes all bouts on that date + any undercards added later automatically!)*")
                new_dates = [f"DATE:{dk}" for dk in sorted(pro_dates.keys()) if st.checkbox(f"🔄 **Full Card: {pro_dates[dk]['label']}** ({pro_dates[dk]['count']} bouts listed • auto-adds new undercards)", value=(dk in cur_dates), key=f"chk_dt_{active_lg}_{dk}")]
                st.divider(); st.markdown("**🥊 Or Pick Individual Pro Bouts**")
                new_sel = [pf["id"] for pf in pro_open if st.checkbox(f"**{pf['fighter_a']} vs {pf['fighter_b']}** ({format_fight_times(pf['lock_time'])})", value=(pf["id"] in cur_ids), key=f"chk_{active_lg}_{pf['id']}")]
                if st.form_submit_button("✅ Save Fight Card & Auto-Sync Settings", type="primary", use_container_width=True):
                    supabase.table("leagues").update({"selected_fights": ",".join(new_dates + [fid for fid in new_sel if fid not in new_dates])}).eq("league_name", active_lg).execute(); clear_db_cache(); st.success("✅ Saved! Any undercards added to your synced date(s) will appear automatically."); st.rerun()
        else:
            with st.form("private_league_add_fight"):
                ev_n = st.text_input("Event / Show Name", value=f"{active_lg} Fight Night", placeholder="e.g. Friday Night Club Show")
                fd1, fd2 = st.columns(2)
                f_dt, f_tm = fd1.date_input("Default Fight Date (Used if line has no date)"), fd2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:30", "%H:%M").time())
                bulk_bouts = st.text_area("Bouts / Multi-Date Schedule (1 per line — optional: YYYY-MM-DD HH:MM | Fighter A vs Fighter B)", placeholder="Tommy Fury vs Darren Till\n2026-12-28 20:00 | Liam Smith vs Josh Kelly", height=100)
                if st.form_submit_button("➕ Publish Bout(s) / Schedule to My Card", type="primary") and is_clean_text(ev_n) and bulk_bouts.strip():
                    def_dt_str = f"{f_dt.isoformat()} {f_tm.strftime('%H:%M')}"
                    parsed_list = parse_schedule_lines(bulk_bouts, def_dt_str, ZoneInfo("Europe/London"))
                    added_c = 0
                    for fa_n, fb_n, b_nt, b_iso in parsed_list:
                        if is_clean_text(fa_n) and is_clean_text(fb_n):
                            supabase.table("fights").insert({"id": f"custom-{active_lg.lower()}-{uuid.uuid4().hex[:8]}", "event_name": ev_n.strip(), "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": b_nt, "lock_time": b_iso, "status": "OPEN", "league_scope": active_lg}).execute()
                            added_c += 1
                    if added_c:
                        clear_db_cache(); st.rerun()
                    else:
                        st.error("⚠️ Enter at least one valid **Fighter A vs Fighter B** line.")
        loc_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] not in ["FINISHED", "CANCELLED"]]
        if loc_open:
            with st.expander("🏆 Grade Finished Custom Bout", expanded=True):
                sl_loc = st.pills("Tap Custom Bout:", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in loc_open], default=f"{loc_open[0]['fighter_a']} vs {loc_open[0]['fighter_b']} ({loc_open[0]['id'][-8:]})", key="loc_grade_pill")
                tf_loc = next(f for f in loc_open if f["id"].endswith((sl_loc or loc_open[0]["id"]).split("(")[-1].replace(")", "")))
                lw = st.segmented_control("Outcome:", [tf_loc["fighter_a"], tf_loc["fighter_b"], "Draw", "🚫 Cancelled"], default=tf_loc["fighter_a"], key="loc_w") or tf_loc["fighter_a"]
                lm = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO", key="loc_m") if not lw.startswith("🚫") else "Cancelled"
                lr_grp = st.segmented_control("Stoppage Round Band:", ROUND_GROUP_PILLS, default=ROUND_GROUP_PILLS[1], key="loc_r_grp") if lm == "KO/TKO" else None
                lr = (2 if lr_grp.startswith("⚡") else (6 if lr_grp.startswith("🔥") else 10)) if lr_grp else None
                if st.button("Publish Custom Result", type="primary", key="pub_local_btn"):
                    st_val = "CANCELLED" if lw.startswith("🚫") else "FINISHED"
                    supabase.table("fights").update({"status": st_val, "actual_winner": ("Cancelled" if st_val == "CANCELLED" else lw), "actual_method": lm, "actual_round": lr}).eq("id", tf_loc["id"]).execute(); clear_db_cache(); st.rerun()
        with st.expander(f"🗑️ Delete Local Predictor ({active_lg})", expanded=False):
            st.warning(f"Permanently deletes **{active_lg}**, its custom bouts, and all player picks in this group. Your Main Pro account is unaffected.")
            if st.checkbox(f"Yes, permanently delete {active_lg}", key=f"chk_del_lg_{active_lg}") and st.button(f"🗑️ Delete {active_lg} Now", type="primary", use_container_width=True, key=f"btn_del_lg_{active_lg}"):
                leave_or_delete_local_league(active_lg, check_user, all_leagues); st.session_state["my_picks_active_lg"], st.session_state["active_league"], st.session_state["active_invite"] = "GLOBAL", "GLOBAL", ""; st.rerun()
        st.divider()
    elif active_lg != "GLOBAL" and supabase:
        with st.expander(f"🚪 Finished With {active_lg}? Leave & Remove From My Page", expanded=False):
            st.caption("Removes this Local Predictor and your group picks from your page. Your Main Pro account and picks stay safe.")
            if st.checkbox(f"Yes, remove {active_lg} from my page", key=f"chk_lv_lg_{active_lg}") and st.button(f"🚪 Leave & Remove {active_lg}", type="primary", use_container_width=True, key=f"btn_lv_lg_{active_lg}"):
                leave_or_delete_local_league(active_lg, check_user, all_leagues); st.session_state["my_picks_active_lg"], st.session_state["active_league"], st.session_state["active_invite"] = "GLOBAL", "GLOBAL", ""; st.rerun()

    disp_rows = [p for p in my_rows if (p.get("league_code") or "GLOBAL").strip().upper() == active_lg]
    if disp_rows:
        p_sum = compute_player_summary(disp_rows, fight_lookup)
        sm1, sm2, sm3, sm4 = st.columns(4)
        sm1.metric("🏆 Season Points", p_sum["pts"]); sm2.metric("🎯 Exact Calls", p_sum["exact"])
        sm3.metric("📈 Win Accuracy", f"{p_sum['acc']}%" if p_sum["scored"] > 0 else "—"); sm4.metric("🔥 Best Streak", f"{p_sum['streak']}x")
    st.subheader("📋 My Current Locked-In Picks")
    top_l, top_r = st.columns([3, 1.2])
    if active_lg == "GLOBAL": top_l.info(f"🌍 **Main Pro Fight Predictor** — Active Slip for **{check_user}**")
    else: top_l.success(f"🏠 Local Predictor: **{active_lg}** — Active Slip for **{check_user}**")
    if top_r.button("✏️ Go to Fight Card / Edit Picks", type="primary", use_container_width=True, key="edit_picks_nav_btn"):
        st.session_state["next_page"] = "🥊 Make Fight Picks"; st.rerun()
    if active_lg != "GLOBAL" and (act_logo or act_prize or act_spon or act_slogo or act_ex_sp or act_hof):
        render_branded_league_header(active_lg, act_prize, act_logo, act_spon, act_slogo, act_ex_sp, act_hof)
    if active_lg != "GLOBAL" and inv and league_info.get("creator_username", "").lower() != check_user.lower():
        with st.expander(f"📲 Share {active_lg} QR Card (.png), Sponsor A4 Poster, TV Mode & Social Links", expanded=False):
            render_local_invite_kit(active_lg, inv, key_suffix="member_slip", prize_note=act_prize, logo_b64=act_logo, spon_txt=act_spon, slogo_b64=act_slogo, extra_sponsors=act_ex_sp)
    if not disp_rows:
        st.info("You haven't locked in picks for this predictor yet — click **Go to Fight Card** above!")
    else:
        slip_groups = {}
        for p in disp_rows:
            f = fight_lookup.get(p["fight_id"])
            if not f: continue
            dk, dl, _ = get_tiered_date_bucket(f.get("lock_time"))
            slip_groups.setdefault(dk, {"label": dl, "items": []})["items"].append((p, f))
        s_keys = sorted(slip_groups.keys(), key=lambda k: (0 if k.startswith("Y-") else (1 if k.startswith("M-") else 2), k))
        today_dk = f"D-{datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')}"
        def_dk = today_dk if today_dk in slip_groups else (next((k for k in s_keys if k.startswith("D-") and k >= today_dk), s_keys[-1]) if s_keys else "")
        d_opts, d_map = [], {}
        for dk in s_keys: lbl = f"{slip_groups[dk]['label']} ({len(slip_groups[dk]['items'])})"; d_opts.append(lbl); d_map[lbl] = dk
        all_lbl = f"🗓️ All ({len(disp_rows)})"; d_opts.append(all_lbl); d_map[all_lbl] = "ALL"
        def_lbl = next((o for o in d_opts if d_map[o] == def_dk), d_opts[0])
        sel_slip_d = st.pills("📅 Filter My Picks by Fight Night / Archive:", d_opts, default=def_lbl, key=f"slip_date_pills_{active_lg}") or def_lbl
        shown_pairs = [pair for dk in s_keys for pair in slip_groups[dk]["items"]] if d_map[sel_slip_d] == "ALL" else slip_groups[d_map[sel_slip_d]]["items"]
        with st.expander("📲 Share My Fight Night Picks (WhatsApp, X, Facebook & Telegram)", expanded=False):
            s_txt = build_share_slip_text(check_user, active_lg, [x[0] for x in shown_pairs], fight_lookup, inv); st.code(s_txt, language="text")
            s_lnk = build_local_invite_link(active_lg, inv) if (active_lg != "GLOBAL" and inv) else APP_SHARE_URL
            sx_u, sfb_u, stg_u = build_social_urls(s_txt, s_lnk)
            sc1, sc2, sc3, sc4 = st.columns(4)
            sc1.link_button("📲 WhatsApp", build_whatsapp_url(s_txt), use_container_width=True); sc2.link_button("𝕏 X", sx_u, use_container_width=True)
            sc3.link_button("📘 Facebook", sfb_u, use_container_width=True); sc4.link_button("✈️ Telegram", stg_u, use_container_width=True)
        for p, f in shown_pairs:
            with st.container(border=True):
                ci, cs = st.columns([3, 1.5])
                m_lbl = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
                r_lbl = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                x2_lbl = " 🔥2X" if is_double_points_fight(f) else ""
                ci.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}**{x2_lbl} — Pick: **{p['pick_winner']}{m_lbl}{r_lbl}**")
                if f["status"] == "CANCELLED": cs.info("🚫 Cancelled / Void (0 pts)")
                elif f["status"] == "FINISHED": cs.success(f"Finished (+{calculate_fight_points(p, f)[0]} pts)")
                elif is_locked(f["lock_time"]):
                    hrs_ago = (datetime.now(timezone.utc) - datetime.fromisoformat(str(f["lock_time"]).replace(" ", "T").replace("Z", "+00:00"))).total_seconds() / 3600
                    if hrs_ago >= 8: cs.info("⏳ Awaiting Official Result")
                    else: cs.warning("🔒 Locked (In Play)")
                else:
                    if cs.button("✏️ Open to Edit", key=f"edit_pick_btn_{active_lg}_{f['id']}", use_container_width=True):
                        b_dk, _, _ = get_tiered_date_bucket(f.get("lock_time"))
                        st.session_state["active_league"], st.session_state["jump_date_bucket"], st.session_state["edit_target_fight"], st.session_state["next_page"] = active_lg, b_dk, f["id"], "🥊 Make Fight Picks"; st.rerun()
elif selected_page == "🏆 Leaderboard":
    lh1, lh2, lh3 = st.columns([2.5, 1.2, 1.1])
    lh1.subheader("Fight Night & Season Standings")
    if lh3.button("🔄 Refresh", use_container_width=True, key="lb_refresh_btn"): clear_db_cache(); st.rerun()
    cur_yr = datetime.now(ZoneInfo("Europe/London")).year
    past_yrs = sorted({datetime.fromisoformat(str(f["lock_time"]).replace(" ", "T").replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London")).year for f in all_fights if f.get("lock_time") and datetime.fromisoformat(str(f["lock_time"]).replace(" ", "T").replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London")).year < cur_yr}, reverse=True)
    cm1, cm2 = st.columns([1.5, 1.5])
    tf_opts = [f"🏆 {cur_yr} Season"] + [f"📁 {y} Archive" for y in past_yrs] + ["📅 Last 7 Days", "🌐 All-Time"]
    t_frame = cm2.segmented_control("Timeframe:", tf_opts, default=tf_opts[0], key="lb_tf_seg") or tf_opts[0]
    if is_logged_in:
        u_lgs = get_user_local_leagues(st.session_state["active_user"], all_picks, all_leagues)
        cur_act = st.session_state.get("active_league", "GLOBAL")
        saved_codes = ["GLOBAL"] + [lg for lg in u_lgs if lg != "GLOBAL"] + ([cur_act] if cur_act not in (["GLOBAL"] + u_lgs) else [])
        lb_opts = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in saved_codes] + ["🔍 Search Other"]
        def_lb = lb_opts[next((i for i, c in enumerate(saved_codes) if c == cur_act), 0)]
        picked_lb = cm1.pills("🎯 Tap Leaderboard:", lb_opts, default=def_lb, key="logged_in_lb_pills") or def_lb
        f_lg = cm1.text_input("Enter Local Predictor Name:", value=qp_league, placeholder="e.g. REDLIONPUB").strip().upper() if picked_lb.startswith("🔍") else ("GLOBAL" if picked_lb == "🌍 Main Pro" else picked_lb.replace("🏠 ", "").strip().upper())
    else:
        b_opts = ["🌍 Main Pro", "🏠 Local Predictor"]
        b_mode = cm1.segmented_control("Which Predictor?", b_opts, default=b_opts[0], key="guest_lb_seg") or b_opts[0]
        f_lg = cm1.text_input("Enter Local Predictor Name:", value=(qp_league if qp_league != "GLOBAL" else ""), placeholder="e.g. REDLIONPUB").strip().upper() if b_mode.startswith("🏠") else "GLOBAL"
    if lh2.button("📺 Venue TV Mode", use_container_width=True, key="launch_tv_btn"):
        st.query_params["view"] = "tv"
        if f_lg: st.query_params["league"] = f_lg
        st.rerun()
    lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex_sp, lb_hof = "", "", "", "", [], ""
    if f_lg and f_lg != "GLOBAL" and f_lg in all_leagues:
        lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex_sp, lb_hof = unpack_league_branding(all_leagues[f_lg].get("prize_note", ""))
        if lb_logo or lb_prize or lb_spon or lb_slogo or lb_ex_sp or lb_hof:
            render_branded_league_header(f_lg, lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex_sp, lb_hof)
    if f_lg:
        render_ringside_corner(f_lg, all_leagues, current_user=st.session_state.get("active_user", ""), is_admin=is_admin_view)
    crowd_pct = {fid: {w: sum(1 for x in [p for p in all_picks if p["fight_id"] == fid] if x["pick_winner"] == w) / max(1, len([p for p in all_picks if p["fight_id"] == fid])) for w in {x["pick_winner"] for x in [p for p in all_picks if p["fight_id"] == fid]}} for fid in fight_lookup}
    board = {m: {"Player": m, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": False} for m in (get_league_roster(f_lg, all_leagues, all_picks) if (f_lg and f_lg != "GLOBAL" and f_lg in all_leagues) else [])}
    breakdown_rows = []
    for p in all_picks:
        p_lg, f_obj = (p.get("league_code") or "GLOBAL").strip().upper(), fight_lookup.get(p["fight_id"], {})
        is_global_pro = (f_obj.get("league_scope") or "GLOBAL").strip().upper() == "GLOBAL"
        if not f_lg or (p_lg != f_lg and not (f_lg == "GLOBAL" and is_global_pro)): continue
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": True})["_has"] = True
        if f_obj and (f_obj.get("status") or "").strip().upper() == "FINISHED":
            lk_s = str(f_obj.get("lock_time") or "").replace(" ", "T")
            dt_uk_y = datetime.fromisoformat(lk_s.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London")).year
            if t_frame.startswith("🏆") and dt_uk_y != cur_yr: continue
            if t_frame.startswith("📁") and dt_uk_y != int(t_frame.split()[1]): continue
            if t_frame.startswith("📅") and datetime.fromisoformat(lk_s.replace("Z", "+00:00")) < (datetime.now(timezone.utc) - timedelta(days=7)): continue
            pts, ex = calculate_fight_points(p, f_obj)
            board[ek]["Total Points"] += pts; board[ek]["Exact Calls"] += (1 if ex else 0); board[ek]["Winners"] += (1 if pts > 0 else 0)
            breakdown_rows.append({"Player": ek, "Bout": f"{f_obj['fighter_a']} vs {f_obj['fighter_b']}", "Pick": f"{p['pick_winner']} ({p.get('pick_method', '')})", "Result": f"{f_obj.get('actual_winner')} ({f_obj.get('actual_method', '')})", "Pts": pts})
            if pts > 0:
                board[ek]["_streak"] += 1; board[ek]["_best"] = max(board[ek]["_best"], board[ek]["_streak"])
                if crowd_pct.get(f_obj["id"], {}).get(p["pick_winner"], 1.0) < 0.25: board[ek]["_upsets"] += 1
            else: board[ek]["_streak"] = 0
    if board:
        rows_out = [{"Player": v["Player"], "Status / Badges": " • ".join((["⏳ Pending"] if not v["_has"] else []) + ([f"🔥 {v['_best']}x Streak"] if v["_best"] >= 3 else []) + (["🎯 Sniper"] if v["Exact Calls"] >= 2 else []) + (["💎 Underdog Hunter"] if v["_upsets"] >= 1 else [])) or "✅ Picks In", "Winners": v["Winners"], "Exact Calls": v["Exact Calls"], "Total Points": v["Total Points"]} for v in board.values()]
        df = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
        scores_t = [tuple(df.loc[i, ["Total Points", "Exact Calls", "Winners"]]) for i in range(len(df))]
        ranks = [("👑 Joint #1" if scores_t.count(sc) > 1 else "👑 #1 Winner") if (scores_t.index(sc) == 0 and sc[0] > 0) else (f"T-#{scores_t.index(sc)+1}" if scores_t.count(sc) > 1 else f"#{scores_t.index(sc)+1}") for sc in scores_t]
        df.insert(0, "Rank", ranks)
        lb_view = st.segmented_control("Layout:", ["📱 Mobile Cards", "📊 Compact Table"], default="📱 Mobile Cards", key="lb_layout_seg") or "📱 Mobile Cards"
        if lb_view.startswith("📱"):
            cur_u_low = st.session_state.get("active_user", "").strip().lower()
            for i in range(len(df)):
                r_row = df.iloc[i]; is_me = bool(cur_u_low and r_row["Player"].strip().lower() == cur_u_low); rk_str = str(r_row["Rank"])
                rk_bg = "#36290d" if "#1" in rk_str else ("#1a2234" if rk_str.endswith("#2") else ("#281a14" if rk_str.endswith("#3") else "#0d1017"))
                rk_fg = "#f3d98b" if "#1" in rk_str else ("#cbd5e1" if rk_str.endswith("#2") else ("#fdba74" if rk_str.endswith("#3") else "#94a3b8"))
                rk_bd = "border:1px solid #d4af37;" if "#1" in rk_str else "border:1px solid #262d40;"
                you_tag = "<span class='badge-pill' style='background:#14532d; color:#86efac; border:1px solid #22c55e; margin-left:6px;'>⭐ YOU</span>" if is_me else ""
                with st.container(border=True):
                    c_left, c_right = st.columns([2.6, 1.1])
                    c_left.markdown(f"<div style='display:flex; align-items:center; flex-wrap:wrap; gap:6px;'><span class='badge-pill' style='background:{rk_bg}; color:{rk_fg}; {rk_bd} margin:0; font-size:13px;'>{rk_str}</span><span style='font-size:18px; font-weight:800;'>{r_row['Player']}</span>{you_tag}</div>", unsafe_allow_html=True)
                    c_left.caption(f"🎯 **{r_row['Exact Calls']}** Exact  •  ✅ **{r_row['Winners']}** Winners  •  {r_row['Status / Badges']}")
                    c_right.markdown(f"<div style='text-align:right; line-height:1.1;'><div style='font-size:22px; font-weight:900; color:#e5c158;'>{r_row['Total Points']}</div><div style='font-size:11px; color:#9ca3af; font-weight:700;'>PTS</div></div>", unsafe_allow_html=True)
        else: st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("⚖️ **Tie-Breaker Order:** 1. Total Points → 2. Exact Calls → 3. Correct Winners (still level = shared joint rank).")
        lb_title = "Main Pro Predictor" if f_lg == "GLOBAL" else f_lg
        top_lines = [f"🏆 {lb_title} Standings ({t_frame}):"] + [f"{df.loc[i, 'Rank']} {df.loc[i, 'Player']} — {df.loc[i, 'Total Points']} pts ({df.loc[i, 'Exact Calls']} exact)" for i in range(min(10, len(df)))]
        share_lb_url = build_local_invite_link(f_lg, all_leagues[f_lg]["invite_code"]) if (f_lg != "GLOBAL" and f_lg in all_leagues) else APP_SHARE_URL
        sh1, sh2 = st.columns(2)
        sh1.link_button("📲 Share Top 10 on WhatsApp", build_whatsapp_url("\n".join(top_lines + ["", f"Play 100% Free 👉 {share_lb_url}"])), use_container_width=True)
        podium_bytes = generate_podium_recap_png_bytes(lb_title, t_frame, df, len(df), logo_b64=lb_logo, spon_txt=lb_spon, slogo_b64=lb_slogo, extra_sponsors=lb_ex_sp)
        sh2.download_button("🏆 Download Winner Podium Card (.png)", podium_bytes, f"{f_lg.lower()}-podium-recap.png", "image/png", key=f"dl_pod_{f_lg}", use_container_width=True)
        if breakdown_rows:
            with st.expander("📊 Points Breakdown by Finished Bout", expanded=False): st.dataframe(pd.DataFrame(breakdown_rows), use_container_width=True, hide_index=True)
    else: st.info("No scored picks yet for this predictor/timeframe.")
elif selected_page == "🔐 Promoter Admin":
    st.subheader("Master Admin Control & Full Site Overview")
    pwd = st.text_input("Admin Password", type="password")
    if pwd == ADMIN_PASSWORD and supabase:
        reg_players = get_all_registered_players(all_picks, all_leagues)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Fights", len(all_fights)); m2.metric("Leagues", len([k for k in all_leagues if k != "GLOBAL" and all_leagues[k].get("invite_code") not in ["REQ-PENDING", "CHAT-WALL"]])); m3.metric("Accounts", len(reg_players)); m4.metric("Picks", len(all_picks))
        if st.button("📩 Send Test Admin Email", key="test_adm_email_btn"):
            ok, info = send_admin_alert_email("🥊 Test Alert — Ringside Predictor", "Your Streamlit Gmail alerts are working!")
            if ok:
                st.success(info)
            else:
                st.error(f"Email failed: {info}")
        uk_tz, today_uk = ZoneInfo("Europe/London"), f"D-{datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')}"
        f_by_date = {}
        for f in all_fights:
            dk, dl, _ = get_tiered_date_bucket(f.get("lock_time"))
            f_by_date.setdefault(dk, {"label": dl, "fights": []})["fights"].append(f)
        adm_dkeys = sorted(f_by_date.keys(), key=lambda k: (0 if k.startswith("Y-") else (1 if k.startswith("M-") else 2), k))
        def_adk = today_uk if today_uk in f_by_date else (next((k for k in adm_dkeys if k.startswith("D-") and k >= today_uk), adm_dkeys[-1]) if adm_dkeys else "")
        past_ungraded = [f for f in all_fights if (f.get("status") or "").upper() not in ["FINISHED", "CANCELLED"] and is_locked(f.get("lock_time"))]
        if "adm_built_kit" in st.session_state:
            bk = st.session_state["adm_built_kit"]
            st.success(f"🎉 **{bk['league']}** is LIVE with **{bk['count']} bout(s)**! Organiser Email: **{bk['contact']}**")
            st.info(f"🔑 **Host Access Created:** Nickname: **`{bk['host_user']}`**  |  Access Code: **`{bk['host_pw']}`**  |  Group Code: **`{bk['code']}`**")
            magic_host_url = build_host_magic_link(bk["league"], bk["host_user"], bk["host_pw"])
            host_handoff = (
                f"Hi there,\n\n"
                f"Your custom Fight Night Predictor for {bk['league']} is all built and ready for your event!\n\n"
                f"1-Tap Host Dashboard Link (logs you straight into your control panel to add/grade bouts, auto-sync Pro Fight Nights, or update sponsors):\n"
                f"{magic_host_url}\n\n"
                f"Manual Login Backup:\n"
                f"• Website: {APP_SHARE_URL}\n"
                f"• Host Nickname: {bk['host_user']}\n"
                f"• Host Access Code: {bk['host_pw']}\n"
                f"• Player Group Invite Code: {bk['code']}\n\n"
                f"I've also attached your Printable A4 QR Poster to this email — anyone at the venue can scan it with their phone camera to enter for free.\n\n"
                f"Best of luck with the show!\n"
                f"Ringside Boxing Predictor"
            )
            st.markdown("**📧 Spam-Safe Email Handoff Template (Copy & Paste into Gmail with the A4 Poster PDF attached):**")
            st.code(host_handoff, language="text")
            render_local_invite_kit(bk["league"], bk["code"], key_suffix="adm_auto_built", prize_note=bk.get("prize", ""), logo_b64=bk.get("logo", ""), spon_txt=bk.get("spon", ""), slogo_b64=bk.get("slogo", ""))
            if st.button("✖ Close Poster & Login Kit", key="close_adm_kit_btn"): st.session_state.pop("adm_built_kit", None); st.rerun()
        pending_reqs = [lg for lg in all_leagues.values() if lg.get("invite_code") == "REQ-PENDING"]
        if pending_reqs:
            with st.expander(f"🎤 1-Click Auto-Build Requests ({len(pending_reqs)} Waiting)", expanded=True):
                for rq in pending_reqs:
                    raw_note, rq_logo, _, rq_slogo, _, _ = unpack_league_branding(rq.get("prize_note") or "")
                    parts = dict(item.split(":", 1) for item in raw_note.split("||") if ":" in item) if "||" in raw_note else {"CONTACT": "See Email", "DT": f"{datetime.now(uk_tz).strftime('%Y-%m-%d')} 19:00", "PRIZE": "", "SPON": "", "TIP": "Free", "BOUTS": raw_note}
                    st.markdown(f"### 🥊 {rq['league_name']} — *{rq['creator_username']}* ({parts.get('TIP', 'Free')})")
                    if rq_logo or rq_slogo:
                        ic1, ic2 = st.columns(2)
                        if rq_logo: ic1.image(io.BytesIO(base64.b64decode(rq_logo)), width=64, caption="Club Logo")
                        if rq_slogo: ic2.image(io.BytesIO(base64.b64decode(rq_slogo)), width=64, caption="Sponsor Logo")
                    st.caption(f"📞 Contact: **{parts.get('CONTACT', '')}** • 🕒 Default Lock (UK): **{parts.get('DT', '')}**")
                    ul1, ul2 = st.columns(2)
                    adm_rq_logo = ul1.file_uploader("🖼️ Upload / Replace Club Logo", type=["png", "jpg", "jpeg", "webp"], key=f"adm_rq_logo_{rq['league_name']}")
                    adm_rq_slogo = ul2.file_uploader("🤝 Upload / Replace Sponsor Logo", type=["png", "jpg", "jpeg", "webp"], key=f"adm_rq_slogo_{rq['league_name']}")
                    ed_bouts = st.text_area("Review / Edit Bouts or Multi-Date Schedule (optional: YYYY-MM-DD HH:MM | Fighter A vs Fighter B):", value=parts.get("BOUTS", ""), height=105, key=f"ed_rq_b_{rq['league_name']}")
                    ec1, ec2 = st.columns(2)
                    ed_prize = ec1.text_input("Offline Prize Note:", value=parts.get("PRIZE", ""), key=f"ed_rq_p_{rq['league_name']}").strip()
                    ed_spon = ec2.text_input("Local Sponsor Shoutout:", value=parts.get("SPON", ""), key=f"ed_rq_sp_{rq['league_name']}").strip()
                    bc1, bc2 = st.columns([2.5, 1])
                    if bc1.button(f"⚡ Auto-Build {rq['league_name']} + Host Login Now", type="primary", use_container_width=True, key=f"auto_bld_{rq['league_name']}"):
                        nc = generate_invite_code()
                        base_u = re.sub(r"[^A-Za-z0-9_]", "", rq["creator_username"])[:14] or rq["league_name"][:14]
                        if len(base_u) < 3: base_u = f"Host_{rq['league_name'][:10]}"
                        host_u = f"{base_u}_{random.randint(10, 99)}" if find_existing_nickname(base_u, all_picks, all_leagues)[0] else base_u
                        host_pw = "RING" + "".join(random.choices(string.digits, k=3))
                        packed_host = pack_pin_and_recovery(host_pw)
                        final_logo = encode_logo_to_b64(adm_rq_logo) if adm_rq_logo else rq_logo
                        final_slogo = encode_logo_to_b64(adm_rq_slogo) if adm_rq_slogo else rq_slogo
                        parsed_schedule = parse_schedule_lines(ed_bouts, parts.get("DT", ""), uk_tz)
                        built_cnt = 0
                        for fa_n, fb_n, b_nt, b_iso in parsed_schedule:
                            supabase.table("fights").insert({"id": f"custom-{rq['league_name'].lower()}-{uuid.uuid4().hex[:8]}", "event_name": f"{rq['creator_username']} Fight Night", "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": b_nt, "lock_time": b_iso, "status": "OPEN", "league_scope": rq["league_name"]}).execute(); built_cnt += 1
                        packed_brand = pack_league_branding(ed_prize[:80], final_logo, ed_spon[:90], final_slogo)
                        supabase.table("leagues").update({"invite_code": nc, "creator_username": host_u, "prize_note": packed_brand, "members": f"AUTH:{host_u}:{packed_host}"}).eq("league_name", rq["league_name"]).execute()
                        clear_db_cache(); st.session_state["adm_built_kit"] = {"league": rq["league_name"], "code": nc, "count": built_cnt, "contact": parts.get("CONTACT", ""), "prize": ed_prize[:80], "logo": final_logo, "spon": ed_spon[:90], "slogo": final_slogo, "host_user": host_u, "host_pw": host_pw}; st.rerun()
                    if bc2.button("🗑️ Delete", use_container_width=True, key=f"clr_req_{rq['league_name']}"):
                        supabase.table("leagues").delete().eq("league_name", rq["league_name"]).execute(); clear_db_cache(); st.rerun()
        with st.expander(f"🏆 1. Grade Fight & Award Bonus Points ({len(past_ungraded)} Past Ungraded)", expanded=False):
            if all_fights:
                g_flt = st.segmented_control("Filter:", [f"⏳ Past Ungraded ({len(past_ungraded)})", "📅 By Date / Archive", f"📋 All ({len(all_fights)})"], default=(f"⏳ Past Ungraded ({len(past_ungraded)})" if past_ungraded else "📅 By Date / Archive"), key="adm_g_flt") or "📅 By Date / Archive"
                if g_flt.startswith("⏳") and past_ungraded: pool = past_ungraded
                elif g_flt.startswith("📅") and adm_dkeys:
                    d_opts = [f"{f_by_date[k]['label']} ({len(f_by_date[k]['fights'])})" for k in adm_dkeys]; d_map = {f"{f_by_date[k]['label']} ({len(f_by_date[k]['fights'])})": k for k in adm_dkeys}
                    sel_do = st.pills("Tap Fight Night Date / Archive:", d_opts, default=next((o for o in d_opts if d_map[o] == def_adk), d_opts[0]), key="adm_grade_dpills") or d_opts[0]
                    pool = f_by_date[d_map[sel_do]]["fights"]
                else: pool = all_fights
                b_opts = [f"{'✅' if f['status']=='FINISHED' else ('🚫' if f['status']=='CANCELLED' else '⏳')} {f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in pool]
                sel_b = st.pills("Tap Bout to Grade:", b_opts, default=b_opts[0], key="adm_grade_bpills") or b_opts[0]
                tf = next(f for f in pool if f["id"].startswith(sel_b.split("[")[-1].replace("]", "")))
                aw = st.segmented_control("Outcome:", [tf["fighter_a"], tf["fighter_b"], "Draw", "🚫 Cancelled / Void"], default=tf["fighter_a"], key="adm_aw") or tf["fighter_a"]
                if aw.startswith("🚫"):
                    if st.button("Mark Bout as Cancelled / Void (0 pts)", type="primary", use_container_width=True): supabase.table("fights").update({"status": "CANCELLED", "actual_winner": "Cancelled", "actual_method": "Cancelled", "actual_round": None}).eq("id", tf["id"]).execute(); clear_db_cache(); st.rerun()
                else:
                    am = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO", key="adm_am") or "KO/TKO"
                    ar = st.pills("Exact Round (1–12):", list(range(1, 13)), default=6, key="adm_ar") if am == "KO/TKO" else None
                    if st.button("Save Official Result & Bonus Points", type="primary", use_container_width=True): supabase.table("fights").update({"status": "FINISHED", "actual_winner": aw, "actual_method": am, "actual_round": ar}).eq("id", tf["id"]).execute(); clear_db_cache(); st.rerun()
        with st.expander("➕ 2. Add Pro / Undercard / Bulk Saturday Card", expanded=False):
            add_mode = st.segmented_control("Mode:", ["🥊 Single Bout", "📋 Bulk Paste Full Fight Card"], default="🥊 Single Bout", key="adm_add_mode") or "🥊 Single Bout"
            if add_mode.startswith("🥊"):
                with st.form("adm_add_pro_fight_form"):
                    a_ev = st.text_input("Event / TV Broadcaster", value="Pro Fight Night • 📺 DAZN UK")
                    ac1, ac2 = st.columns(2); a_fa, a_fb = ac1.text_input("Fighter A (Red Corner)"), ac2.text_input("Fighter B (Blue Corner)")
                    aw1, aw2 = st.columns(2); a_wt, a_ti = aw1.text_input("Weight Division (Optional)"), aw2.text_input("Title Belt(s) (Optional)")
                    a_2x = st.checkbox("🔥 Flag as 2x Double-Points Main Event", key="adm_add_2x")
                    ad1, ad2 = st.columns(2); a_dt, a_tm = ad1.date_input("Fight Date"), ad2.time_input("Ringwalk Lock Time (UK)")
                    a_scope = st.text_input("League Scope (GLOBAL = Auto-syncs to subscribed leagues!)", value="GLOBAL").strip().upper() or "GLOBAL"
                    if st.form_submit_button("➕ Publish Bout", type="primary", use_container_width=True) and a_fa.strip() and a_fb.strip():
                        lock_iso = datetime.combine(a_dt, a_tm).replace(tzinfo=uk_tz).astimezone(timezone.utc).isoformat()
                        supabase.table("fights").insert({"id": f"pro-{uuid.uuid4().hex[:10]}", "event_name": a_ev.strip(), "fighter_a": a_fa.strip(), "fighter_b": a_fb.strip(), "weight_class": a_wt.strip(), "title_info": (f"{a_ti.strip()} [2X]".strip() if a_2x else a_ti.strip()), "lock_time": lock_iso, "status": "OPEN", "league_scope": a_scope}).execute(); clear_db_cache(); st.success("Published!"); st.rerun()
            else:
                with st.form("adm_bulk_pro_card_form"):
                    b_ev = st.text_input("Event / TV Broadcaster", value="Pro Fight Night • 📺 DAZN UK")
                    bd1, bd2 = st.columns(2); b_dt, b_tm = bd1.date_input("Card Date", key="blk_dt"), bd2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:30", "%H:%M").time(), key="blk_tm")
                    b_lines = st.text_area("Paste Full Card (1 per line — add [2X] in brackets for Main Event, e.g. Fighter A vs Fighter B (Heavyweight • [2X])):", height=130)
                    if st.form_submit_button("⚡ Publish Entire Fight Card", type="primary", use_container_width=True) and b_lines.strip():
                        parsed_card = parse_schedule_lines(b_lines, f"{b_dt.isoformat()} {b_tm.strftime('%H:%M')}", uk_tz)
                        for fa_n, fb_n, b_nt, b_iso in parsed_card:
                            is_main = "[2X]" in b_nt.upper(); clean_wt = clean_title_text(b_nt)
                            supabase.table("fights").insert({"id": f"pro-{uuid.uuid4().hex[:10]}", "event_name": b_ev.strip(), "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": clean_wt, "title_info": ("[2X]" if is_main else ""), "lock_time": b_iso, "status": "OPEN", "league_scope": "GLOBAL"}).execute()
                        clear_db_cache(); st.success(f"Published {len(parsed_card)} bouts!"); st.rerun()
        with st.expander("📺 3. Edit TV Broadcaster, 2x Main Event, Weight Division & Titles", expanded=False):
            if adm_dkeys:
                ed_opts = [f_by_date[k]['label'] for k in adm_dkeys]; ed_map = {f_by_date[k]['label']: k for k in adm_dkeys}
                sel_eo = st.pills("Tap Fight Night Date / Archive:", ed_opts, default=next((o for o in ed_opts if ed_map[o] == def_adk), ed_opts[0]), key="adm_ed_dpills") or ed_opts[0]
                ed_dk = ed_map[sel_eo]; s_tv = st.pills("Tap TV Broadcaster for Whole Card:", ["DAZN UK", "TNT Sports", "Sky Sports", "Amazon Prime Video UK", "Netflix"], default="DAZN UK", key="adm_tv_pills") or "DAZN UK"
                if st.button(f"Apply 📺 {s_tv} to All Bouts on {f_by_date[ed_dk]['label']}", type="primary", use_container_width=True):
                    for f in f_by_date[ed_dk]["fights"]: supabase.table("fights").update({"event_name": f"Pro Fight Night • 📺 {s_tv}"}).eq("id", f["id"]).execute()
                    clear_db_cache(); st.rerun()
                eb_opts = [f"{'🔥 ' if is_double_points_fight(f) else ''}{f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in f_by_date[ed_dk]["fights"]]
                sel_eb = st.pills("Or Tap Single Bout to Edit Details:", eb_opts, default=eb_opts[0], key="adm_ed_bpills") or eb_opts[0]
                rf = next(f for f in f_by_date[ed_dk]["fights"] if f["id"].startswith(sel_eb.split("[")[-1].replace("]", "")))
                clean_old_wt = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", rf.get("weight_class") or "", flags=re.IGNORECASE).strip()
                nev, nwt, nti = st.text_input("Event / TV", value=rf.get("event_name") or ""), st.text_input("Weight Division", value=clean_old_wt), st.text_input("Title Belt(s)", value=clean_title_text(rf.get("title_info")))
                is_2x_chk = st.checkbox("🔥 Flag as 2x Double-Points Main Event (+10 Winner / +6 Method / +10 Round Band)", value=is_double_points_fight(rf), key=f"adm_2x_{rf['id']}")
                if st.button("Save Bout Details", use_container_width=True):
                    final_ti = f"{nti.strip()} [2X]".strip() if is_2x_chk else nti.strip()
                    supabase.table("fights").update({"event_name": nev.strip(), "weight_class": nwt.strip(), "title_info": final_ti}).eq("id", rf["id"]).execute(); clear_db_cache(); st.rerun()
        with st.expander(f"👥 4. Registered Players ({len(reg_players)}) & Password Reset", expanded=False):
            if reg_players:
                df_reg = pd.DataFrame(reg_players); st.dataframe(df_reg, use_container_width=True, hide_index=True)
                st.download_button("📥 Export Players CSV", df_reg.to_csv(index=False).encode("utf-8"), "registered-players.csv", "text/csv", key="exp_reg_csv", use_container_width=True)
                sel_u = st.pills("Tap Player Account:", [r["Nickname"] for r in reg_players], default=reg_players[0]["Nickname"], key="adm_u_pills") or reg_players[0]["Nickname"]
                u_act = st.segmented_control("Action:", ["🔑 Reset Password", "🗑️ Delete Account Completely"], default="🔑 Reset Password", key="adm_u_act") or "🔑 Reset Password"
                if u_act.startswith("🔑"):
                    ap = st.text_input("New Temporary Password (6+ chars)", key="adm_rst_p").strip()
                    if st.button(f"Update Password for {sel_u}", type="primary", use_container_width=True) and len(ap) >= 6:
                        _, old_pins = find_existing_nickname(sel_u, all_picks, all_leagues)
                        old_rec = next((unpack_pin_and_recovery(x)[1] for x in (old_pins or []) if unpack_pin_and_recovery(x)[1]), "")
                        update_user_credentials_everywhere(sel_u, f"{hash_pw(ap)}|{old_rec}" if old_rec else hash_pw(ap), all_leagues)
                        st.success(f"Password reset across all leagues for **{sel_u}**!"); st.rerun()
                elif st.button(f"🗑️ Permanently Delete {sel_u}", type="primary", use_container_width=True): delete_player_completely(sel_u, all_leagues); st.rerun()
        with st.expander(f"🗑️ 5. Manage / Delete Fights ({len(all_fights)}) & Local Leagues ({len([k for k in all_leagues if k != 'GLOBAL' and all_leagues[k].get('invite_code') not in ['REQ-PENDING', 'CHAT-WALL']])})", expanded=False):
            m_tab = st.segmented_control("Manage:", ["🥊 Fights", "🏠 Local Leagues", "📋 Individual Picks", "🔄 Reset Season"], default="🥊 Fights", key="adm_m_seg") or "🥊 Fights"
            if m_tab.startswith("🥊") and adm_dkeys:
                df_f = pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "league_scope", "status", "lock_time"]]
                st.download_button("📥 Export Fights CSV", df_f.to_csv(index=False).encode("utf-8"), "fights-export.csv", "text/csv", key="exp_f_csv", use_container_width=True)
                dd_opts = [f_by_date[k]['label'] for k in adm_dkeys]; dd_map = {f_by_date[k]['label']: k for k in adm_dkeys}
                sel_dd = st.pills("Tap Date / Archive:", dd_opts, default=next((o for o in dd_opts if dd_map[o] == def_adk), dd_opts[0]), key="adm_del_dpills") or dd_opts[0]
                db_opts = [f"{f['fighter_a']} vs {f['fighter_b']} [{f['id'][:6]}]" for f in f_by_date[dd_map[sel_dd]]["fights"]]
                sel_db = st.pills("Tap Bout to Delete:", db_opts, default=db_opts[0], key="adm_del_bpills") or db_opts[0]
                df_obj = next(f for f in f_by_date[dd_map[sel_dd]]["fights"] if f["id"].startswith(sel_db.split("[")[-1].replace("]", "")))
                if st.button(f"🗑️ Delete {df_obj['fighter_a']} vs {df_obj['fighter_b']}", type="primary", use_container_width=True): supabase.table("picks").delete().eq("fight_id", df_obj["id"]).execute(); supabase.table("fights").delete().eq("id", df_obj["id"]).execute(); clear_db_cache(); st.rerun()
            elif m_tab.startswith("🏠"):
                lkeys = sorted([k for k in all_leagues.keys() if k != "GLOBAL" and all_leagues[k].get("invite_code") not in ["REQ-PENDING", "CHAT-WALL"]])
                if lkeys:
                    st.dataframe(pd.DataFrame([{"League": k, "Host": all_leagues[k].get("creator_username"), "Code": all_leagues[k].get("invite_code"), "Prize": unpack_league_branding(all_leagues[k].get("prize_note", ""))[0], "Sponsor 1": unpack_league_branding(all_leagues[k].get("prize_note", ""))[2]} for k in lkeys]), use_container_width=True, hide_index=True)
                    dl_lg = st.pills("Tap League to Manage / Edit Branding, Hall of Fame & Sponsors:", lkeys, default=lkeys[0], key="adm_del_lg_pills") or lkeys
                    lg_pr, lg_lg, lg_sp, lg_slg, lg_ex, lg_hf = unpack_league_branding(all_leagues[dl_lg].get("prize_note", ""))
                    ex2_a = lg_ex[0] if len(lg_ex) >= 1 else {"text": "", "logo": ""}
                    ex3_a = lg_ex[1] if len(lg_ex) >= 2 else {"text": "", "logo": ""}
                    al1, al2 = st.columns(2)
                    adm_up_logo = al1.file_uploader(f"🖼️ Club Logo for {dl_lg}", type=["png", "jpg", "jpeg", "webp"], key=f"adm_set_logo_{dl_lg}")
                    adm_up_slogo = al2.file_uploader(f"🤝 Sponsor 1 Logo for {dl_lg}", type=["png", "jpg", "jpeg", "webp"], key=f"adm_set_slogo_{dl_lg}")
                    al3, al4 = st.columns(2)
                    adm_up_slogo2 = al3.file_uploader(f"🤝 Sponsor 2 Logo for {dl_lg}", type=["png", "jpg", "jpeg", "webp"], key=f"adm_set_slogo2_{dl_lg}")
                    adm_up_slogo3 = al4.file_uploader(f"🤝 Sponsor 3 Logo for {dl_lg}", type=["png", "jpg", "jpeg", "webp"], key=f"adm_set_slogo3_{dl_lg}")
                    with st.form(f"adm_brand_form_{dl_lg}"):
                        bc_1, bc_2 = st.columns(2)
                        adm_pr_in = bc_1.text_input("Offline Prize Note", value=lg_pr)
                        adm_hf_in = bc_2.text_input("Club Hall of Fame Strip", value=lg_hf)
                        adm_sp_in = st.text_input("Sponsor 1 Shoutout", value=lg_sp)
                        bs_1, bs_2 = st.columns(2)
                        adm_sp2_in = bs_1.text_input("Sponsor 2 Shoutout (Optional)", value=ex2_a.get("text", ""))
                        adm_sp3_in = bs_2.text_input("Sponsor 3 Shoutout (Optional)", value=ex3_a.get("text", ""))
                        if st.form_submit_button(f"💾 Save Branding, Hall of Fame & Sponsors for {dl_lg}", type="primary", use_container_width=True):
                            f_lg_b = encode_logo_to_b64(adm_up_logo) if adm_up_logo else lg_lg
                            f_slg_b = encode_logo_to_b64(adm_up_slogo) if adm_up_slogo else lg_slg
                            f_slg2_b = encode_logo_to_b64(adm_up_slogo2) if adm_up_slogo2 else ex2_a.get("logo", "")
                            f_slg3_b = encode_logo_to_b64(adm_up_slogo3) if adm_up_slogo3 else ex3_a.get("logo", "")
                            ex_l = [{"text": adm_sp2_in[:90], "logo": f_slg2_b}, {"text": adm_sp3_in[:90], "logo": f_slg3_b}]
                            supabase.table("leagues").update({"prize_note": pack_league_branding(adm_pr_in[:80], f_lg_b, adm_sp_in[:90], f_slg_b, ex_l, adm_hf_in[:110])}).eq("league_name", dl_lg).execute()
                            clear_db_cache(); st.success(f"✅ Updated **{dl_lg}**!"); st.rerun()
                    with st.expander(f"📲 View / Download Sponsor QR Card, A4 Poster & TV Link for {dl_lg}", expanded=True):
                        render_local_invite_kit(dl_lg, all_leagues[dl_lg]["invite_code"], key_suffix=f"adm_lk_{dl_lg}", prize_note=lg_pr, logo_b64=lg_lg, spon_txt=lg_sp, slogo_b64=lg_slg, extra_sponsors=lg_ex)
                    if st.button(f"🗑️ Delete League {dl_lg}", type="primary", use_container_width=True): supabase.table("picks").delete().eq("league_code", dl_lg).execute(); supabase.table("fights").delete().eq("league_scope", dl_lg).execute(); supabase.table("leagues").delete().eq("league_name", dl_lg).execute(); clear_db_cache(); st.rerun()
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
                    supabase.table("picks").delete().eq("username", tp["username"]).eq("fight_id", tp["fight_id"]).eq("league_code", tp.get("league_code", "GLOBAL")).execute(); clear_db_cache(); st.rerun()
            elif m_tab.startswith("🔄"):
                if st.checkbox("Yes, clear all player picks and reset points to 0", key="confirm_lb_reset") and st.button("Reset Leaderboard Now", type="primary", use_container_width=True): supabase.table("picks").delete().neq("username", "").execute(); clear_db_cache(); st.rerun()

components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');if(!i.dataset.kb){i.dataset.kb='1';i.addEventListener('focus',()=>i.blur());}});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
render_tip_and_footer()
