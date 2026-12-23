import os
import re
import io
import uuid
import time
import base64
import string
import random
import smtplib
import urllib.parse
from email.mime.text import MIMEText
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from PIL import Image, ImageDraw

from scoring import (
    ROUND_GROUP_PILLS, format_round_group_label, is_double_points_fight,
    clean_title_text, format_fight_times, get_tiered_date_bucket, is_locked,
)
from media import (
    get_default_brand_logo_b64, encode_logo_to_b64, pack_league_branding,
    unpack_league_branding, get_all_sponsors, generate_qr_png_bytes,
    generate_a4_poster_pdf_bytes, build_whatsapp_url,
)
from auth_db import (
    supabase, clear_db_cache, send_admin_alert_email, pack_pin_and_recovery,
    unpack_pin_and_recovery, hash_pw, generate_invite_code, is_clean_name,
    is_clean_text, find_existing_nickname, get_league_roster,
)

DEFAULT_APP_URL = "https://streamlit.app"
APP_SHARE_URL = st.secrets.get("APP_SHARE_URL", os.environ.get("APP_SHARE_URL", DEFAULT_APP_URL)).strip().rstrip("/") or DEFAULT_APP_URL
TIP_JAR_URL = st.secrets.get("TIP_JAR_URL", st.secrets.get("TIP_URL", os.environ.get("TIP_JAR_URL", "")))
AFFILIATE_URL = st.secrets.get("AFFILIATE_URL", os.environ.get("AFFILIATE_URL", ""))
AFFILIATE_TEXT = st.secrets.get("AFFILIATE_TEXT", "🔥 Fight Night Free Bets & Boosted Boxing Odds (18+ T&Cs Apply)")
AMAZON_GEAR_URL = st.secrets.get("AMAZON_GEAR_URL", st.secrets.get("AMAZON_URL", os.environ.get("AMAZON_GEAR_URL", "")))
AMAZON_GEAR_TEXT = st.secrets.get("AMAZON_GEAR_TEXT", "🥊 Shop Official Boxing Gloves, Heavy Bags & Training Gear on Amazon")
NOTIFY_EMAIL = st.secrets.get("NOTIFY_EMAIL", os.environ.get("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com"))
GMAIL_APP_PASSWORD = st.secrets.get("GMAIL_APP_PASSWORD", os.environ.get("GMAIL_APP_PASSWORD", ""))


def build_invite_link(league_code, invite_code):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'league': league_code, 'code': invite_code})}"


def build_tv_link(league_code):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'view': 'tv', 'league': league_code})}"


def build_host_magic_link(league_code, host_user, host_pw):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'league': league_code, 'host': host_user, 'key': host_pw})}"


def build_social_urls(msg_text, link_url):
    x_u = urllib.parse.urlunparse(("https", "twitter.com", "/intent/tweet", "", urllib.parse.urlencode({"text": msg_text}), ""))
    fb_u = urllib.parse.urlunparse(("https", "https://facebook.com", "/sharer/sharer.php", "", urllib.parse.urlencode({"u": link_url, "quote": msg_text}), ""))
    tg_u = urllib.parse.urlunparse(("https", "t.me", "/share/url", "", urllib.parse.urlencode({"url": link_url, "text": msg_text}), ""))
    return x_u, fb_u, tg_u


def send_user_confirmation_email(to_email, org_name, league_name):
    if not NOTIFY_EMAIL or not GMAIL_APP_PASSWORD or not to_email:
        return False
    try:
        body = (
            f"Hi {org_name},\n\n"
            f"Thanks for requesting your free custom Fight Night Predictor for {league_name}.\n\n"
            f"We're setting up your custom fight card, printable A4 QR poster, and Host Access login now. "
            f"We will reply directly to this email thread as soon as it's ready!\n\n"
            f"Best regards,\nFinal Bell Boxing Predictor"
        )
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = f"Request Received: {league_name} Fight Night Predictor"
        msg["From"] = f"Final Bell Predictor <{NOTIFY_EMAIL}>"
        msg["To"] = to_email.strip()
        msg["Reply-To"] = NOTIFY_EMAIL
        with smtplib.SMTP_SSL("https://gmail.com", 465, timeout=8) as srv:
            srv.login(NOTIFY_EMAIL, GMAIL_APP_PASSWORD.replace(" ", ""))
            srv.send_message(msg)
        return True
    except Exception:
        return False


def render_monetization_banners():
    if AFFILIATE_URL:
        st.markdown(
            f"<div style='background:linear-gradient(90deg,#0d1017,#1a1714);border:1px solid #d4af37;border-radius:10px;padding:9px 12px;margin:8px 0;text-align:center;'>"
            f"<a href='{AFFILIATE_URL}' target='_blank' rel='nofollow sponsored noopener' style='color:#f3d98b;font-weight:700;text-decoration:none;'>{AFFILIATE_TEXT} 👉</a>"
            f"<div style='font-size:10.5px;color:#94a3b8;margin-top:2px;'>Ad / Partner Link • 18+ Please Gamble Responsibly (GambleAware.org)</div></div>",
            unsafe_allow_html=True,
        )
    if AMAZON_GEAR_URL:
        st.markdown(
            f"<div style='background:linear-gradient(90deg,#11141d,#211910);border:1px solid #b48a28;border-radius:10px;padding:9px 12px;margin:8px 0;text-align:center;'>"
            f"<a href='{AMAZON_GEAR_URL}' target='_blank' rel='nofollow sponsored noopener' style='color:#fde68a;font-weight:700;text-decoration:none;'>{AMAZON_GEAR_TEXT} 👉</a>"
            f"<div style='font-size:10.5px;color:#cbd5e1;margin-top:2px;'>Ad • As an Amazon Associate I earn from qualifying purchases.</div></div>",
            unsafe_allow_html=True,
        )


def render_footer():
    render_monetization_banners()
    if TIP_JAR_URL:
        st.divider()
        tc1, tc2 = st.columns([3, 1.3])
        tc1.markdown("🥊 **Enjoying the Free Predictor?** Help keep the servers & live odds running!")
        tc2.link_button("🎤 Tip the Promoter", TIP_JAR_URL, use_container_width=True)
    st.divider()
    st.caption("100% Free to Play • Entertainment only • 18+ GambleAware.org • As an Amazon Associate I earn from qualifying purchases.")
    st.caption("📩 Questions, Club/Pub Partnerships or Password Help: freeboxingfightnightpredictor@gmail.com")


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
    y_card = 305
    for idx in range(min(3, len(df_standings))):
        row = df_standings.iloc[idx]
        bg_c, bd_c, fg_c, role_lbl = medals[idx]
        draw.rounded_rectangle([68, y_card, W - 68, y_card + 162], radius=18, fill=bg_c, outline=bd_c, width=4)
        draw.text((104, y_card + 36), role_lbl, fill=fg_c, anchor="lm", font_size=20)
        draw.text((104, y_card + 86), str(row["Player"])[:22], fill="#ffffff", anchor="lm", font_size=46)
        draw.text((104, y_card + 132), f"{row['Exact Calls']} Exact Calls  |  {row['Winners']} Winners", fill="#cbd5e1", anchor="lm", font_size=21)
        draw.text((W - 104, y_card + 74), f"{row['Total Points']}", fill="#e5c158", anchor="rm", font_size=56)
        draw.text((W - 104, y_card + 122), "POINTS", fill=fg_c, anchor="rm", font_size=20)
        y_card += 182

    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        draw.rounded_rectangle([68, 862, W - 68, 982], radius=14, fill="#0d1017", outline="#d4af37", width=2)
        draw.text((cx, 888), "OFFICIAL LOCAL EVENT SPONSORS" if len(all_sp) > 1 else "OFFICIAL LOCAL EVENT SPONSOR", fill="#e5c158", anchor="mm", font_size=18)
        sp_joined = "  |  ".join([s["text"] for s in all_sp if s.get("text")])
        if sp_joined:
            draw.text((cx, 932), sp_joined[:68], fill="#ffffff", anchor="mm", font_size=21)
    else:
        clean_tf = re.sub(r"[^\w\s\-/()]", "", str(timeframe_lbl)).strip()
        draw.text((cx, 915), f"{clean_tf}  |  PLAY 100% FREE NEXT FIGHT NIGHT", fill="#cbd5e1", anchor="mm", font_size=24)

    draw.text((cx, 1020), "FINAL BELL BOXING PREDICTOR  |  UK-BOXING-PREDICTOR.STREAMLIT.APP", fill="#94a3b8", anchor="mm", font_size=19)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
