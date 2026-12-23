import os
import re
import io
import uuid
import base64
import string
import random
import smtplib
import urllib.parse
from email.mime.text import MIMEText
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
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
    hash_pw, generate_invite_code, is_clean_name, is_clean_text,
    find_existing_nickname, get_league_roster,
)

DEFAULT_APP_URL = "https://" + "uk-boxing-predictor." + "streamlit." + "app"
APP_SHARE_URL = st.secrets.get("APP_SHARE_URL", os.environ.get("APP_SHARE_URL", DEFAULT_APP_URL)).strip().rstrip("/") or DEFAULT_APP_URL
TIP_JAR_URL = st.secrets.get("TIP_JAR_URL", st.secrets.get("TIP_URL", os.environ.get("TIP_JAR_URL", "")))
AFFILIATE_URL = st.secrets.get("AFFILIATE_URL", os.environ.get("AFFILIATE_URL", ""))
AFFILIATE_TEXT = st.secrets.get("AFFILIATE_TEXT", "🔥 Fight Night Free Bets & Boosted Boxing Odds (18+ T&Cs Apply)")
AMAZON_GEAR_URL = st.secrets.get("AMAZON_GEAR_URL", st.secrets.get("AMAZON_URL", os.environ.get("AMAZON_GEAR_URL", "")))
AMAZON_GEAR_TEXT = st.secrets.get("AMAZON_GEAR_TEXT", "🥊 Shop Official Boxing Gloves, Heavy Bags & Training Gear on Amazon")
NOTIFY_EMAIL = st.secrets.get("NOTIFY_EMAIL", os.environ.get("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com"))
GMAIL_APP_PASSWORD = st.secrets.get("GMAIL_APP_PASSWORD", os.environ.get("GMAIL_APP_PASSWORD", ""))
SMTP_HOST = "smtp." + "gmail." + "com"
def build_invite_link(league_code, invite_code):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'league': league_code, 'code': invite_code})}"

def build_tv_link(league_code):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'view': 'tv', 'league': league_code})}"

def build_host_magic_link(league_code, host_user, host_pw):
    return f"{APP_SHARE_URL}/?{urllib.parse.urlencode({'league': league_code, 'host': host_user, 'key': host_pw})}"

def build_social_urls(msg_text, link_url):
    x_u = urllib.parse.urlunparse(("https", "twitter." + "com", "/intent/tweet", "", urllib.parse.urlencode({"text": msg_text}), ""))
    fb_u = urllib.parse.urlunparse(("https", "www." + "facebook." + "com", "/sharer/sharer.php", "", urllib.parse.urlencode({"u": link_url, "quote": msg_text}), ""))
    tg_u = urllib.parse.urlunparse(("https", "t." + "me", "/share/url", "", urllib.parse.urlencode({"url": link_url, "text": msg_text}), ""))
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
        with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=8) as srv:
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

def render_unpicked_reminder_box(league_code, invite_code, unpicked_names):
    if not unpicked_names:
        return
    inv_url = build_invite_link(league_code, invite_code)
    names_str = ", ".join(unpicked_names)
    rem_msg = f"🔔 LAST BELL REMINDER ({league_code}): {names_str} — get your fight night picks locked in before ringwalk!\n\nTap here (100% Free):\n{inv_url}"
    with st.expander(f"🔔 Last Bell Reminder — {len(unpicked_names)} Player(s) Pending", expanded=False):
        st.caption(f"Still awaiting picks from: **{names_str}**")
        st.code(rem_msg, language="text")
        st.link_button("📲 Send Reminder on WhatsApp", build_whatsapp_url(rem_msg), use_container_width=True)
def render_ringside_corner(league_code, all_leagues, current_user="", is_admin=False):
    chat_key = f"CHAT_{league_code.strip().upper()}"
    raw_chat = (all_leagues.get(chat_key, {}).get("prize_note") or "").strip()
    raw_items = [x for x in raw_chat.split(";;") if len(x.split("|", 2)) == 3]
    lg_host = (all_leagues.get(league_code, {}).get("creator_username") or "").strip().lower()
    can_mod = is_admin or (current_user and lg_host == current_user.strip().lower())
    with st.expander(f"💬 Ringside Corner — Fight Night Chat ({len(raw_items)})", expanded=(len(raw_items) > 0)):
        if raw_items:
            for real_idx in range(max(0, len(raw_items) - 15), len(raw_items)):
                ts_s, u_s, txt_s = raw_items[real_idx].split("|", 2)
                msg_html = f"<div style='background:#0d1017; border-left:3px solid #d4af37; padding:7px 11px; border-radius:8px; margin-bottom:6px; font-size:13px;'><strong style='color:#f3d98b;'>{u_s}</strong> <span style='color:#6b7280; font-size:11px;'>({ts_s} UK)</span><br/><span style='color:#f3f4f6;'>{txt_s}</span></div>"
                if can_mod and supabase:
                    mc1, mc2 = st.columns([6.5, 0.8])
                    mc1.markdown(msg_html, unsafe_allow_html=True)
                    if mc2.button("🗑️", key=f"del_msg_{league_code}_{real_idx}"):
                        kept = [m for i, m in enumerate(raw_items) if i != real_idx]
                        supabase.table("leagues").update({"prize_note": ";;".join(kept)}).eq("league_name", chat_key).execute()
                        clear_db_cache()
                        st.rerun()
                else:
                    st.markdown(msg_html, unsafe_allow_html=True)
        else:
            st.caption("🥊 Quiet at ringside so far — share your fight night prediction below!")
        if current_user and supabase:
            with st.form(f"ringside_form_{league_code}", clear_on_submit=True):
                c_in, c_btn = st.columns([3.5, 1.1])
                msg_in = c_in.text_input("Message:", placeholder="e.g. Mid-round stoppage tonight! 🔥", label_visibility="collapsed")
                if c_btn.form_submit_button("💬 Post", type="primary", use_container_width=True) and is_clean_text(msg_in, 140):
                    ts_uk = datetime.now(ZoneInfo("Europe/London")).strftime("%a %H:%M")
                    safe_m = msg_in.strip().replace("|", "/").replace(";;", ";")
                    new_e = f"{ts_uk}|{current_user.strip()}|{safe_m}"
                    upd = (raw_items + [new_e])[-25:]
                    if chat_key in all_leagues:
                        supabase.table("leagues").update({"prize_note": ";;".join(upd)}).eq("league_name", chat_key).execute()
                    else:
                        supabase.table("leagues").insert({"league_name": chat_key, "invite_code": "CHAT-WALL", "creator_username": "SYSTEM", "selected_fights": "", "prize_note": ";;".join(upd), "members": ""}).execute()
                    clear_db_cache()
                    st.rerun()
def render_local_invite_kit(league_code, invite_code, key_suffix="kit", prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    inv_url = build_invite_link(league_code, invite_code)
    tv_url = build_tv_link(league_code)
    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    sp_names = " | ".join([s["text"] for s in all_sp if s.get("text")])
    prize_line = f"\n🏆 Group Prize: {prize_note} (Handled offline by host)" if prize_note else ""
    spon_line = f"\n🤝 Sponsored by: {sp_names}" if sp_names else ""
    msg = f"🥊 Join my Boxing Fight Predictor: {league_code}!{prize_line}{spon_line}\n\n100% Free — tap to enter:\n{inv_url}\n\n(League: {league_code} | Code: {invite_code})"
    x_u, fb_u, tg_u = build_social_urls(msg, inv_url)
    c1, c2 = st.columns([1.2, 2.2])
    c1.image(generate_qr_png_bytes(inv_url, logo_b64), caption=f"Scan to join {league_code}", width=180)
    c1.download_button("📥 QR Card (.png)", generate_qr_png_bytes(inv_url, logo_b64), f"{league_code.lower()}-qr.png", "image/png", key=f"dl_qr_{key_suffix}", use_container_width=True)
    c1.download_button("🖨️ A4 Poster (.pdf)", generate_a4_poster_pdf_bytes(league_code, invite_code, inv_url, prize_note, logo_b64, spon_txt, slogo_b64, extra_sponsors), f"{league_code.lower()}-poster.pdf", "application/pdf", key=f"dl_pdf_{key_suffix}", use_container_width=True)
    c2.markdown("**Direct Invite Link:**")
    c2.code(inv_url, language="text")
    c2.markdown("**📺 Venue Big-Screen TV Link:**")
    c2.code(tv_url, language="text")
    c2.markdown("**Invite Message:**")
    c2.code(msg, language="text")
    b1, b2, b3, b4 = c2.columns(4)
    b1.link_button("📲 WhatsApp", build_whatsapp_url(msg), use_container_width=True)
    b2.link_button("𝕏 X", x_u, use_container_width=True)
    b3.link_button("📘 Facebook", fb_u, use_container_width=True)
    b4.link_button("✈️ Telegram", tg_u, use_container_width=True)

def build_share_slip_text(username, league_code, user_picks_list, fight_lookup, invite_code=""):
    title = "Main Pro Card" if league_code == "GLOBAL" else league_code
    lines = [f"🥊 {username}'s Fight Night Picks ({title}):"]
    for p in user_picks_list:
        f = fight_lookup.get(p["fight_id"])
        if f:
            m_txt = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
            r_txt = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
            lines.append(f"• {f['fighter_a']} vs {f['fighter_b']}: {p['pick_winner']}{m_txt}{r_txt}")
    join_url = build_invite_link(league_code, invite_code) if (league_code != "GLOBAL" and invite_code) else APP_SHARE_URL
    lines.append(f"\nPlay 100% Free & Beat My Picks 👉 {join_url}")
    return "\n".join(lines)
@st.dialog("✅ Picks Locked In!")
def show_confirmation_modal(username, league_code, picks_list, fight_lookup, invite_code="", logo_b64=""):
    disp_logo = logo_b64 or get_default_brand_logo_b64()
    if disp_logo:
        try:
            st.image(io.BytesIO(base64.b64decode(disp_logo)), width=64)
        except Exception:
            pass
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
    share_lnk = build_invite_link(league_code, invite_code) if (league_code != "GLOBAL" and invite_code) else APP_SHARE_URL
    x_u, fb_u, tg_u = build_social_urls(share_msg, share_lnk)
    st.code(share_msg, language="text")
    c1, c2, c3, c4 = st.columns(4)
    c1.link_button("📲 WhatsApp", build_whatsapp_url(share_msg), use_container_width=True)
    c2.link_button("𝕏 X", x_u, use_container_width=True)
    c3.link_button("📘 Facebook", fb_u, use_container_width=True)
    c4.link_button("✈️ Telegram", tg_u, use_container_width=True)
    render_monetization_banners()
    if st.button("View My Full Slip", type="primary", use_container_width=True):
        st.rerun()

VENUE_OFFER_HTML = """
<div style='background:linear-gradient(135deg,#0c1018 0%,#141927 65%,#21170b 100%);border:1px solid rgba(212,175,55,0.55);border-radius:14px;padding:12px 14px;margin:8px 0;'>
    <div style='color:#e5c158;font-weight:800;font-size:13.5px;margin-bottom:5px;'>🏟️ FOR BOXING CLUBS, GYMS, PUBS &amp; PROMOTERS — 100% FREE SETUP</div>
    <div style='font-size:12px;color:#e5e7eb;line-height:1.5;'>
        • <strong>🥊 Custom Show Card or Full Season Schedule:</strong> Pre-loaded with your home show bouts or Saturday schedule.<br/>
        • <strong>📺 Live Venue Big-Screen TV Mode:</strong> Auto-refreshing scoreboard with QR code &amp; rotating local sponsors.<br/>
        • <strong>🤝 Multi-Sponsor Showcase &amp; Printable A4 QR Poster (.pdf):</strong> Feature up to 3 local sponsors on your card, poster &amp; winner podium.
    </div>
</div>
"""
def render_concierge_setup_box(all_leagues, key_prefix="host", show_banner=False):
    if show_banner:
        st.markdown(VENUE_OFFER_HTML, unsafe_allow_html=True)
    with st.expander("📩 Request Done-For-You Club, Gym or Pub Setup + Sponsor Poster (Delivered by Email)", expanded=False):
        if not show_banner:
            st.markdown(VENUE_OFFER_HTML, unsafe_allow_html=True)
        u1, u2 = st.columns(2)
        req_logo = u1.file_uploader("🖼️ Club / Pub Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"req_logo_{key_prefix}")
        req_slogo = u2.file_uploader("🤝 Local Sponsor Logo (Optional)", type=["png", "jpg", "jpeg", "webp"], key=f"req_slogo_{key_prefix}")
        with st.form(f"concierge_req_form_{key_prefix}"):
            c1, c2 = st.columns(2)
            req_org = c1.text_input("Your Name / Club / Gym / Pub", placeholder="e.g. Coach Dave • Witham ABC").strip()
            req_email = c2.text_input("Your Email Address", placeholder="e.g. secretary@club.co.uk").strip()
            c3, c4 = st.columns(2)
            req_lg_name = c3.text_input("Desired League Name", placeholder="e.g. WITHAMABC").strip().upper()
            req_prize = c4.text_input("Offline Prize Note (Optional)", placeholder="e.g. Free Pint / Club Merch").strip()
            req_spon_txt = st.text_input("🤝 Local Sponsor Shoutout (Optional)", placeholder="e.g. Smith & Co Scaffolding — Ringside Banners").strip()
            d1, d2 = st.columns(2)
            req_date = d1.date_input("Default Event Date", key=f"req_dt_{key_prefix}")
            req_time = d2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:00", "%H:%M").time(), key=f"req_tm_{key_prefix}")
            req_bouts = st.text_area("Fight Card / Multi-Date Schedule (1 per line — optional: YYYY-MM-DD HH:MM | Fighter A vs Fighter B)", height=105).strip()
            tipped_chk = st.checkbox("🎤 Optional: I've left a tip for the Promoter", key=f"tip_chk_{key_prefix}")
            if st.form_submit_button("📩 Request Free Setup by Email", type="primary", use_container_width=True):
                if len(req_org) < 2 or "@" not in req_email or "." not in req_email or len(req_bouts) < 5:
                    st.error("⚠️ Enter your Name/Club, valid Email, and at least one Fighter A vs Fighter B bout.")
                else:
                    clean_code = f"REQ-{uuid.uuid4().hex[:6].upper()}"
                    safe_lg = re.sub(r"[^A-Z0-9_-]", "", req_lg_name)[:16] or clean_code
                    if safe_lg in all_leagues:
                        safe_lg = f"{safe_lg[:11]}_{uuid.uuid4().hex[:4].upper()}"
                    dt_str = f"{req_date.isoformat()} {req_time.strftime('%H:%M')}"
                    packed_req = f"CONTACT:{req_email}||DT:{dt_str}||PRIZE:{req_prize[:60]}||SPON:{req_spon_txt[:80]}||TIP:{'Yes' if tipped_chk else 'Free'}||BOUTS:{req_bouts}"
                    stored_note = pack_league_branding(packed_req, encode_logo_to_b64(req_logo), "", encode_logo_to_b64(req_slogo))
                    if supabase:
                        supabase.table("leagues").insert({"league_name": safe_lg, "invite_code": "REQ-PENDING", "creator_username": req_org[:30], "selected_fights": "", "prize_note": stored_note, "members": ""}).execute()
                        clear_db_cache()
                    send_admin_alert_email(f"🥊 Club/Venue Build Request: {req_org} ({safe_lg})", f"Email: {req_email}\nLeague: {safe_lg}\nDate: {dt_str}\n\n{req_bouts}")
                    send_user_confirmation_email(req_email, req_org, safe_lg)
                    st.success("🎉 **Request Sent!** Check your inbox (and Spam/Junk folder) for confirmation.")
def render_host_league_manager(active_lg, check_user, all_fights, all_leagues, all_picks):
    league_info = all_leagues.get(active_lg, {})
    inv = league_info.get("invite_code", "")
    act_prize, act_logo, act_spon, act_slogo, act_ex_sp, act_hof = unpack_league_branding(league_info.get("prize_note", ""))
    st.subheader(f"🛠️ Manage Your League ({active_lg})")
    roster = get_league_roster(active_lg, all_leagues, all_picks)
    picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").strip().upper() == active_lg}
    unpicked_host = [m for m in roster if m.lower() not in picked_u]
    st.success(f"👥 **Players ({len(roster)}):** " + " • ".join([f"**{m}** {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
    if inv and unpicked_host:
        render_unpicked_reminder_box(active_lg, inv, unpicked_host)

    with st.expander("🎨 Edit Branding, Club Hall of Fame & Up to 3 Sponsors", expanded=False):
        up1, up2 = st.columns(2)
        upd_logo = up1.file_uploader("🖼️ Club Logo", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_logo_{active_lg}")
        upd_slogo = up2.file_uploader("🤝 Sponsor 1 Logo", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo_{active_lg}")
        up3, up4 = st.columns(2)
        upd_slogo2 = up3.file_uploader("🤝 Sponsor 2 Logo", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo2_{active_lg}")
        upd_slogo3 = up4.file_uploader("🤝 Sponsor 3 Logo", type=["png", "jpg", "jpeg", "webp"], key=f"upd_lg_slogo3_{active_lg}")
        ex2_cur = act_ex_sp[0] if len(act_ex_sp) >= 1 else {"text": "", "logo": ""}
        ex3_cur = act_ex_sp[1] if len(act_ex_sp) >= 2 else {"text": "", "logo": ""}
        with st.form(f"edit_brand_form_{active_lg}"):
            new_prize = st.text_input("🏆 Offline Prize Note", value=act_prize).strip()
            new_hof = st.text_input("🏅 Club Hall of Fame Strip", value=act_hof).strip()
            new_spon = st.text_input("🤝 Sponsor 1 Shoutout", value=act_spon).strip()
            sc_a, sc_b = st.columns(2)
            new_spon2 = sc_a.text_input("🤝 Sponsor 2 Shoutout", value=ex2_cur.get("text", "")).strip()
            new_spon3 = sc_b.text_input("🤝 Sponsor 3 Shoutout", value=ex3_cur.get("text", "")).strip()
            if st.form_submit_button("💾 Save Branding & Sponsors", use_container_width=True) and supabase:
                f_logo = encode_logo_to_b64(upd_logo) if upd_logo else act_logo
                f_slg1 = encode_logo_to_b64(upd_slogo) if upd_slogo else act_slogo
                f_slg2 = encode_logo_to_b64(upd_slogo2) if upd_slogo2 else ex2_cur.get("logo", "")
                f_slg3 = encode_logo_to_b64(upd_slogo3) if upd_slogo3 else ex3_cur.get("logo", "")
                extra_l = [{"text": new_spon2[:90], "logo": f_slg2}, {"text": new_spon3[:90], "logo": f_slg3}]
                supabase.table("leagues").update({"prize_note": pack_league_branding(new_prize[:80], f_logo, new_spon[:90], f_slg1, extra_l, new_hof[:110])}).eq("league_name", active_lg).execute()
                clear_db_cache()
                st.rerun()
    with st.expander("🥊 Add Custom Club Bouts or Auto-Sync Pro Fight Nights", expanded=False):
        b_choice = st.segmented_control("Source:", ["🌍 Auto-Sync Pro Dates / Bouts", "📅 Add Custom Club Bouts"], default="🌍 Auto-Sync Pro Dates / Bouts", key=f"hb_{active_lg}") or "🌍 Auto-Sync Pro Dates / Bouts"
        if b_choice.startswith("🌍"):
            pro_open = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] == "OPEN"]
            cur_tokens = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
            cur_ids = {x for x in cur_tokens if not x.startswith("DATE:")}
            cur_dates = {x.replace("DATE:", "", 1) for x in cur_tokens if x.startswith("DATE:")}
            pro_dates = {}
            for pf in pro_open:
                dk, dl, _ = get_tiered_date_bucket(pf.get("lock_time"))
                if dk.startswith("D-"):
                    pro_dates.setdefault(dk, {"label": dl, "count": 0})["count"] += 1
            with st.form(f"sync_pro_{active_lg}"):
                new_dates = [f"DATE:{dk}" for dk in sorted(pro_dates.keys()) if st.checkbox(f"🔄 Full Card: {pro_dates[dk]['label']} ({pro_dates[dk]['count']} bouts)", value=(dk in cur_dates), key=f"chk_dt_{active_lg}_{dk}")]
                new_sel = [pf["id"] for pf in pro_open if st.checkbox(f"{pf['fighter_a']} vs {pf['fighter_b']} ({format_fight_times(pf['lock_time'])})", value=(pf["id"] in cur_ids), key=f"chk_{active_lg}_{pf['id']}")]
                if st.form_submit_button("✅ Save Fight Card Settings", type="primary", use_container_width=True) and supabase:
                    supabase.table("leagues").update({"selected_fights": ",".join(new_dates + new_sel)}).eq("league_name", active_lg).execute()
                    clear_db_cache()
                    st.rerun()
        else:
            with st.form(f"add_custom_{active_lg}"):
                ev_n = st.text_input("Show / Event Name", value=f"{active_lg} Fight Night")
                fd1, fd2 = st.columns(2)
                f_dt = fd1.date_input("Default Fight Date")
                f_tm = fd2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:30", "%H:%M").time())
                bulk_bouts = st.text_area("Bouts (1 per line — optional: YYYY-MM-DD HH:MM | Fighter A vs Fighter B)", height=95)
                if st.form_submit_button("➕ Publish Custom Bouts", type="primary", use_container_width=True) and supabase and bulk_bouts.strip():
                    parsed = parse_schedule_lines(bulk_bouts, f"{f_dt.isoformat()} {f_tm.strftime('%H:%M')}", ZoneInfo("Europe/London"))
                    for fa_n, fb_n, b_nt, b_iso in parsed:
                        if is_clean_text(fa_n) and is_clean_text(fb_n):
                            supabase.table("fights").insert({"id": f"custom-{active_lg.lower()}-{uuid.uuid4().hex[:8]}", "event_name": ev_n.strip(), "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": b_nt, "lock_time": b_iso, "status": "OPEN", "league_scope": active_lg}).execute()
                    clear_db_cache()
                    st.rerun()
    loc_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] not in ["FINISHED", "CANCELLED"]]
    if loc_open:
        with st.expander("🏆 Grade Finished Custom Bout", expanded=True):
            tf_loc = st.selectbox("Select Custom Bout:", loc_open, format_func=lambda x: f"{x['fighter_a']} vs {x['fighter_b']}")
            lw = st.segmented_control("Outcome:", [tf_loc["fighter_a"], tf_loc["fighter_b"], "Draw", "🚫 Cancelled"], default=tf_loc["fighter_a"], key="loc_w") or tf_loc["fighter_a"]
            lm = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO", key="loc_m") if not lw.startswith("🚫") else "Cancelled"
            lr_grp = st.segmented_control("Round Band:", ROUND_GROUP_PILLS, default=ROUND_GROUP_PILLS[1], key="loc_rg") if lm == "KO/TKO" else None
            lr = (2 if lr_grp.startswith("⚡") else (6 if lr_grp.startswith("🔥") else 10)) if lr_grp else None
            if st.button("Publish Custom Result", type="primary", use_container_width=True) and supabase:
                st_v = "CANCELLED" if lw.startswith("🚫") else "FINISHED"
                supabase.table("fights").update({"status": st_v, "actual_winner": ("Cancelled" if st_v == "CANCELLED" else lw), "actual_method": lm, "actual_round": lr}).eq("id", tf_loc["id"]).execute()
                clear_db_cache()
                st.rerun()

    with st.expander(f"🗑️ Delete Local League ({active_lg})", expanded=False):
        if st.checkbox(f"Confirm permanent deletion of {active_lg}", key=f"del_chk_{active_lg}"):
            if st.button(f"🗑️ Delete {active_lg} Now", type="primary", use_container_width=True) and supabase:
                supabase.table("picks").delete().eq("league_code", active_lg).execute()
                supabase.table("fights").delete().eq("league_scope", active_lg).execute()
                supabase.table("leagues").delete().eq("league_name", active_lg).execute()
                supabase.table("leagues").delete().eq("league_name", f"CHAT_{active_lg}").execute()
                clear_db_cache()
                st.session_state["active_league"] = "GLOBAL"
                st.rerun()

def render_full_admin_panel(all_fights, all_leagues, all_picks):
    uk_tz = ZoneInfo("Europe/London")
    f_by_date = {}
    for f in all_fights:
        dk, dl, _ = get_tiered_date_bucket(f.get("lock_time"))
        f_by_date.setdefault(dk, {"label": dl, "fights": []})["fights"].append(f)
    adm_dkeys = sorted(f_by_date.keys(), key=lambda k: (0 if k.startswith("Y-") else (1 if k.startswith("M-") else 2), k))
    past_ungraded = [f for f in all_fights if (f.get("status") or "").upper() not in ["FINISHED", "CANCELLED"] and is_locked(f.get("lock_time"))]

    st.success(f"Connected • {len(all_fights)} Fights • {len(all_leagues)} Leagues • {len(all_picks)} Picks")
    ac1, ac2 = st.columns(2)
    if ac1.button("🔄 Refresh DB Cache", use_container_width=True):
        clear_db_cache()
        st.rerun()
    if ac2.button("📩 Test Admin Email", use_container_width=True):
        ok, info = send_admin_alert_email("🥊 Test Alert — Final Bell", "Gmail alerts working!")
        st.success(info) if ok else st.error(info)

    if "adm_built_kit" in st.session_state:
        bk = st.session_state["adm_built_kit"]
        st.success(f"🎉 **{bk['league']}** LIVE ({bk['count']} bouts)!")
        magic_url = build_host_magic_link(bk["league"], bk["host_user"], bk["host_pw"])
        inv_url = build_invite_link(bk["league"], bk["code"])
        tv_url = build_tv_link(bk["league"])
        handoff_msg = (
            f"🥊 Your Fight Night Predictor ({bk['league']}) is LIVE!\n\n"
            f"1️⃣ 1-TAP HOST DASHBOARD LOGIN (Manage bouts, sponsors & results):\n{magic_url}\n"
            f"(Backup Login — Nickname: {bk['host_user']} | PIN: {bk['host_pw']})\n\n"
            f"2️⃣ PLAYER INVITE LINK (Share in WhatsApp / social media):\n{inv_url}\n"
            f"(League Name: {bk['league']} | Invite Code: {bk['code']})\n\n"
            f"3️⃣ VENUE BIG-SCREEN TV LEADERBOARD (Open on pub/club TV):\n{tv_url}\n\n"
            f"Download your printable A4 QR poster & QR card directly from your Host Dashboard!"
        )
        st.markdown("**📋 Copy & Send Full Host Welcome Pack:**")
        st.code(handoff_msg, language="text")
        if bk.get("email"):
            mailto_q = urllib.parse.urlencode({"subject": f"🥊 Your {bk['league']} Fight Night Predictor is LIVE!", "body": handoff_msg})
            st.link_button(f"📧 Open Pre-Filled Email to {bk['email']}", f"mailto:{bk['email']}?{mailto_q}", type="primary", use_container_width=True)
        render_local_invite_kit(bk["league"], bk["code"], key_suffix="adm_built", prize_note=bk.get("prize", ""), logo_b64=bk.get("logo", ""), spon_txt=bk.get("spon", ""), slogo_b64=bk.get("slogo", ""))
        if st.button("✖ Close Kit"):
            st.session_state.pop("adm_built_kit", None)
            st.rerun()
    pending_reqs = [lg for lg in all_leagues.values() if lg.get("invite_code") == "REQ-PENDING"]
    if pending_reqs:
        with st.expander(f"🎤 1-Click Auto-Build Requests ({len(pending_reqs)})", expanded=True):
            for rq in pending_reqs:
                raw_note, rq_logo, _, rq_slogo, _, _ = unpack_league_branding(rq.get("prize_note") or "")
                parts = dict(item.split(":", 1) for item in raw_note.split("||") if ":" in item) if "||" in raw_note else {"CONTACT": "", "DT": f"{datetime.now(uk_tz).strftime('%Y-%m-%d')} 19:00", "PRIZE": "", "SPON": "", "BOUTS": raw_note}
                st.markdown(f"**🥊 {rq['league_name']}** — *{rq['creator_username']}* ({parts.get('CONTACT', '')})")
                ed_bouts = st.text_area("Bouts:", value=parts.get("BOUTS", ""), height=90, key=f"ed_b_{rq['league_name']}")
                ec1, ec2 = st.columns(2)
                ed_prize = ec1.text_input("Prize:", value=parts.get("PRIZE", ""), key=f"ed_p_{rq['league_name']}")
                ed_spon = ec2.text_input("Sponsor:", value=parts.get("SPON", ""), key=f"ed_s_{rq['league_name']}")
                bc1, bc2 = st.columns([2.5, 1])
                if bc1.button(f"⚡ Auto-Build {rq['league_name']}", type="primary", use_container_width=True, key=f"ab_{rq['league_name']}") and supabase:
                    nc = generate_invite_code()
                    base_u = re.sub(r"[^A-Za-z0-9_]", "", rq["creator_username"])[:14] or rq["league_name"][:14]
                    host_u = f"{base_u}_{random.randint(10, 99)}" if find_existing_nickname(base_u, all_picks, all_leagues)[0] else base_u
                    host_pw = "RING" + "".join(random.choices(string.digits, k=3))
                    parsed_sched = parse_schedule_lines(ed_bouts, parts.get("DT", ""), uk_tz)
                    for fa_n, fb_n, b_nt, b_iso in parsed_sched:
                        supabase.table("fights").insert({"id": f"custom-{rq['league_name'].lower()}-{uuid.uuid4().hex[:8]}", "event_name": f"{rq['creator_username']} Fight Night", "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": b_nt, "lock_time": b_iso, "status": "OPEN", "league_scope": rq["league_name"]}).execute()
                    brand = pack_league_branding(ed_prize[:80], rq_logo, ed_spon[:90], rq_slogo)
                    supabase.table("leagues").update({"invite_code": nc, "creator_username": host_u, "prize_note": brand, "members": f"AUTH:{host_u}:{pack_pin_and_recovery(host_pw)}"}).eq("league_name", rq["league_name"]).execute()
                    clear_db_cache()
                    st.session_state["adm_built_kit"] = {"league": rq["league_name"], "code": nc, "count": len(parsed_sched), "prize": ed_prize[:80], "logo": rq_logo, "spon": ed_spon[:90], "slogo": rq_slogo, "host_user": host_u, "host_pw": host_pw, "email": parts.get("CONTACT", "")}
                    st.rerun()
                if bc2.button("🗑️ Delete", use_container_width=True, key=f"dl_rq_{rq['league_name']}") and supabase:
                    supabase.table("leagues").delete().eq("league_name", rq["league_name"]).execute()
                    clear_db_cache()
                    st.rerun()

    with st.expander(f"🏆 1. Grade Fight ({len(past_ungraded)} Past Ungraded)", expanded=bool(past_ungraded)):
        pool = past_ungraded if past_ungraded else all_fights
        if pool:
            tf = st.selectbox("Select Bout:", pool, format_func=lambda x: f"{x['fighter_a']} vs {x['fighter_b']} ({x['status']})")
            aw = st.segmented_control("Outcome:", [tf["fighter_a"], tf["fighter_b"], "Draw", "🚫 Cancelled"], default=tf["fighter_a"], key="adm_aw") or tf["fighter_a"]
            if aw.startswith("🚫"):
                if st.button("Mark Cancelled", type="primary", use_container_width=True) and supabase:
                    supabase.table("fights").update({"status": "CANCELLED", "actual_winner": "Cancelled", "actual_method": "Cancelled", "actual_round": None}).eq("id", tf["id"]).execute()
                    clear_db_cache()
                    st.rerun()
            else:
                am = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO", key="adm_am") or "KO/TKO"
                ar = st.pills("Exact Round:", list(range(1, 13)), default=6, key="adm_ar") if am == "KO/TKO" else None
                if st.button("Save Official Result", type="primary", use_container_width=True) and supabase:
                    supabase.table("fights").update({"status": "FINISHED", "actual_winner": aw, "actual_method": am, "actual_round": ar}).eq("id", tf["id"]).execute()
                    clear_db_cache()
                    st.rerun()

    with st.expander("➕ 2. Bulk Paste Full Pro Card (Add [2X] for Main Event)", expanded=False):
        with st.form("adm_bulk_card"):
            b_ev = st.text_input("Event / TV Broadcaster", value="Pro Fight Night • 📺 DAZN UK")
            bd1, bd2 = st.columns(2)
            b_dt = bd1.date_input("Card Date")
            b_tm = bd2.time_input("Default Lock Time (UK)", value=datetime.strptime("19:30", "%H:%M").time())
            b_lines = st.text_area("Paste Card (e.g. Fighter A vs Fighter B (Heavyweight • [2X])):", height=110)
            if st.form_submit_button("⚡ Publish Card", type="primary", use_container_width=True) and supabase and b_lines.strip():
                parsed = parse_schedule_lines(b_lines, f"{b_dt.isoformat()} {b_tm.strftime('%H:%M')}", uk_tz)
                for fa_n, fb_n, b_nt, b_iso in parsed:
                    is_m = "[2X]" in b_nt.upper()
                    supabase.table("fights").insert({"id": f"pro-{uuid.uuid4().hex[:10]}", "event_name": b_ev.strip(), "fighter_a": fa_n, "fighter_b": fb_n, "weight_class": clean_title_text(b_nt), "title_info": "[2X]" if is_m else "", "lock_time": b_iso, "status": "OPEN", "league_scope": "GLOBAL"}).execute()
                clear_db_cache()
                st.rerun()

    with st.expander("📺 3. Edit TV Broadcaster, 2X Main Event & Delete Fights", expanded=False):
        if adm_dkeys:
            sel_dk = st.selectbox("Select Date:", adm_dkeys, format_func=lambda k: f_by_date[k]["label"])
            s_tv = st.pills("Apply TV to Card:", ["DAZN UK", "TNT Sports", "Sky Sports", "Prime Video", "Netflix"], default="DAZN UK")
            if st.button(f"Set 📺 {s_tv} on All Bouts", use_container_width=True) and supabase:
                for f in f_by_date[sel_dk]["fights"]:
                    supabase.table("fights").update({"event_name": f"Pro Fight Night • 📺 {s_tv}"}).eq("id", f["id"]).execute()
                clear_db_cache()
                st.rerun()
            rf = st.selectbox("Single Bout:", f_by_date[sel_dk]["fights"], format_func=lambda x: f"{x['fighter_a']} vs {x['fighter_b']}")
            is_2x_chk = st.checkbox("🔥 2X Double-Points Main Event", value=is_double_points_fight(rf))
            c_ed1, c_ed2 = st.columns(2)
            if c_ed1.button("💾 Save 2X Flag", use_container_width=True) and supabase:
                ti_clean = clean_title_text(rf.get("title_info"))
                supabase.table("fights").update({"title_info": f"{ti_clean} [2X]".strip() if is_2x_chk else ti_clean}).eq("id", rf["id"]).execute()
                clear_db_cache()
                st.rerun()
            if c_ed2.button("🗑️ Delete Bout", use_container_width=True) and supabase:
                supabase.table("picks").delete().eq("fight_id", rf["id"]).execute()
                supabase.table("fights").delete().eq("id", rf["id"]).execute()
                clear_db_cache()
                st.rerun()

    with st.expander("📦 4. Players, Password Reset, CSV Exports & Local Leagues", expanded=False):
        if all_fights:
            df_f = pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "league_scope", "status", "lock_time"]]
            st.download_button("📥 Export Fights CSV", df_f.to_csv(index=False).encode("utf-8"), "fights-export.csv", "text/csv", use_container_width=True)
        if all_picks:
            f_names = {f["id"]: f"{f['fighter_a']} vs {f['fighter_b']}" for f in all_fights}
            df_p = pd.DataFrame([{"Player": p["username"], "League": p.get("league_code", "GLOBAL"), "Bout": f_names.get(p["fight_id"], p["fight_id"]), "Pick": p["pick_winner"], "Method": p.get("pick_method", ""), "Round": p.get("pick_round")} for p in all_picks])
            st.download_button("📥 Export Picks CSV", df_p.to_csv(index=False).encode("utf-8"), "picks-export.csv", "text/csv", use_container_width=True)
        players = sorted({(p.get("username") or "").strip() for p in all_picks if (p.get("username") or "").strip()}, key=lambda x: x.lower())
        if players:
            sel_u = st.selectbox("Select Player:", players)
            new_pw = st.text_input("New Temporary Password (4+ chars)", key="adm_npw").strip()
            p1, p2 = st.columns(2)
            if p1.button("🔑 Reset Password", use_container_width=True) and len(new_pw) >= 4 and supabase:
                supabase.table("picks").update({"pin": hash_pw(new_pw)}).ilike("username", sel_u).execute()
                clear_db_cache()
                st.success(f"Password updated for **{sel_u}**!")
            if p2.button("🗑️ Delete Player", use_container_width=True) and supabase:
                supabase.table("picks").delete().ilike("username", sel_u).execute()
                clear_db_cache()
                st.rerun()
        lkeys = sorted([k for k in all_leagues.keys() if k != "GLOBAL" and all_leagues[k].get("invite_code") not in ["REQ-PENDING", "CHAT-WALL"]])
        if lkeys:
            dl_lg = st.selectbox("Manage Local League:", lkeys)
            lg_pr, lg_lg, lg_sp, lg_slg, lg_ex, lg_hf = unpack_league_branding(all_leagues[dl_lg].get("prize_note", ""))
            with st.form(f"adm_ed_lg_{dl_lg}"):
                npr = st.text_input("Prize Note", value=lg_pr)
                nhf = st.text_input("Hall of Fame", value=lg_hf)
                nsp = st.text_input("Sponsor 1", value=lg_sp)
                if st.form_submit_button("💾 Update League Branding", use_container_width=True) and supabase:
                    supabase.table("leagues").update({"prize_note": pack_league_branding(npr[:80], lg_lg, nsp[:90], lg_slg, lg_ex, nhf[:110])}).eq("league_name", dl_lg).execute()
                    clear_db_cache()
                    st.rerun()
            if st.button(f"🗑️ Delete League {dl_lg}", use_container_width=True) and supabase:
                supabase.table("picks").delete().eq("league_code", dl_lg).execute()
                supabase.table("fights").delete().eq("league_scope", dl_lg).execute()
                supabase.table("leagues").delete().eq("league_name", dl_lg).execute()
                clear_db_cache()
                st.rerun()
        st.divider()
        if st.checkbox("Confirm full season reset (deletes all picks)", key="adm_rst_all"):
            if st.button("🔄 Reset All Picks to 0", type="primary", use_container_width=True) and supabase:
                supabase.table("picks").delete().neq("username", "").execute()
                clear_db_cache()
                st.rerun()
