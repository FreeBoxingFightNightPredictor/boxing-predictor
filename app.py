import os
import re
import io
import base64
import random
import hashlib
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from styles import inject_mobile_css
from scoring import (
    ROUND_GROUP_MAP, ROUND_GROUP_PILLS, round_num_to_group_code, format_round_group_label,
    is_double_points_fight, clean_title_text, is_locked,
    format_fight_times, get_tiered_date_bucket, get_countdown_badge,
    calculate_fight_points, compute_player_summary, render_crowd_bar,
    fetch_live_boxing_odds_and_sync, get_split_fighter_odds,
)
from media import (
    get_default_brand_logo_b64, encode_logo_to_b64, pack_league_branding,
    unpack_league_branding, get_all_sponsors, generate_qr_png_bytes, build_whatsapp_url,
)
from auth_db import (
    supabase, load_data, clear_db_cache, send_admin_alert_email,
    pack_pin_and_recovery, unpack_pin_and_recovery, hash_pw, check_pw,
    generate_invite_code, is_clean_name, find_existing_nickname,
    record_league_member, get_user_local_leagues, get_league_roster,
    has_recovery_set, check_recovery_word, update_user_credentials_everywhere, leave_local_league,
)
from features import (
    APP_SHARE_URL, build_invite_link, build_social_urls, render_footer,
    generate_podium_recap_png_bytes, render_unpicked_reminder_box,
    render_ringside_corner, render_local_invite_kit, build_share_slip_text,
    show_confirmation_modal, render_concierge_setup_box,
    render_host_league_manager, render_full_admin_panel,
)

st.set_page_config(page_title="Final Bell • Boxing Fight Night Programme & Predictor", page_icon="🔔", layout="wide")
inject_mobile_css()
st.markdown("<style>@import url('https://googleapis.com');</style>", unsafe_allow_html=True)

ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD", os.environ.get("ADMIN_PASSWORD", "Promoter2026"))
all_fights, all_leagues, all_picks = load_data()
live_odds, newly_synced = fetch_live_boxing_odds_and_sync(supabase)
if newly_synced > 0:
    clear_db_cache()
    all_fights, all_leagues, all_picks = load_data()
fight_lookup = {f["id"]: f for f in all_fights}
qp = st.query_params
qp_league = qp.get("league", "").strip().upper()
qp_code = qp.get("code", "").strip().upper()
qp_view = qp.get("view", "").strip().lower()
qp_host = qp.get("host", "").strip()
qp_key = qp.get("key", "").strip()

def get_tv_state_sig(tv_lg):
    if not supabase:
        return ""
    try:
        f_r = supabase.table("fights").select("id,status,actual_winner,actual_method,actual_round").execute().data or []
        p_r = supabase.table("picks").select("username,fight_id,league_code,pick_winner,pick_method,pick_round").execute().data or []
        f_s = sorted(f"{r['id']}:{r.get('status')}:{r.get('actual_winner')}:{r.get('actual_method')}:{r.get('actual_round')}" for r in f_r)
        p_s = sorted(f"{r.get('username')}:{r.get('fight_id')}:{r.get('league_code')}:{r.get('pick_winner')}" for r in p_r if (r.get("league_code") or "GLOBAL").upper() == tv_lg or tv_lg == "GLOBAL")
        return hashlib.sha256(("|".join(f_s) + "||" + "|".join(p_s)).encode()).hexdigest()[:16]
    except Exception:
        return ""

def render_league_branding(league_name, prize_txt="", logo_b64="", spon_txt="", slogo_b64="", extra_sp=None, hof_txt=""):
    if logo_b64 or prize_txt:
        if logo_b64:
            c1, c2 = st.columns([0.8, 5])
            try:
                c1.image(io.BytesIO(base64.b64decode(logo_b64)), width=58)
            except Exception:
                pass
            c2.info(f"🏆 **{league_name} Prize:** {prize_txt or 'Bragging Rights'} *(Handled offline by host)*")
        else:
            st.info(f"🏆 **{league_name} Prize:** {prize_txt} *(Handled offline by host)*")
    if hof_txt:
        st.markdown(f"<div class='hof-strip'>🏅 <strong>Club Hall of Fame:</strong> {hof_txt}</div>", unsafe_allow_html=True)
    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sp)
    if all_sp:
        slot = all_sp[int(datetime.now().timestamp() // 8) % len(all_sp)]
        img_h = f"<img src='data:image/png;base64,{slot['logo']}' style='height:38px; border-radius:6px;'/>" if slot.get("logo") else ""
        st.markdown(f"<div class='sponsor-card'>{img_h}<div><div style='font-size:10px; color:#e5c158; font-weight:800;'>🤝 OFFICIAL LOCAL SPONSOR</div><div style='font-size:13px; color:#fff; font-weight:600;'>{slot.get('text') or league_name}</div></div></div>", unsafe_allow_html=True)

if qp_league and qp_host and qp_key and qp_league in all_leagues and not st.session_state.get("profile_confirmed"):
    _, h_pins = find_existing_nickname(qp_host, all_picks, all_leagues)
    if h_pins and check_pw(qp_key, h_pins):
        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"], st.session_state["next_tab"] = qp_host, qp_key, qp_league, all_leagues[qp_league].get("invite_code", ""), True, "🏟️ Host"
        st.query_params.clear()
        st.rerun()

if qp_view == "card":
    cd_lg = qp_league if (qp_league and qp_league in all_leagues) else "GLOBAL"
    if "card_sig" not in st.session_state:
        st.session_state["card_sig"] = get_tv_state_sig(cd_lg)

    @st.fragment(run_every=8)
    def live_show_programme():
        new_sig = get_tv_state_sig(cd_lg)
        if new_sig and new_sig != st.session_state.get("card_sig"):
            st.session_state["card_sig"] = new_sig
            clear_db_cache()
            st.rerun()

        f_live, l_live, _ = load_data()
        cd_info = l_live.get(cd_lg, {})
        cd_prize, cd_logo, cd_spon, cd_slogo, cd_ex, cd_hof = unpack_league_branding(cd_info.get("prize_note", ""))
        cd_badge_b64 = cd_logo or get_default_brand_logo_b64()
        cd_title = f"FINAL BELL • {cd_lg}" if cd_lg != "GLOBAL" else "FINAL BELL"
        cd_sub = cd_prize if cd_prize else "LIVE SHOW PROGRAMME • MAIN EVENT AT TOP"

        raw_mem = str(cd_info.get("members") or "")
        live_notice = next((x.replace("LIVE:", "", 1) for x in reversed(raw_mem.split("|")) if x.startswith("LIVE:") and x.replace("LIVE:", "", 1).strip()), "")

        st.markdown(
            f"<div style='display:flex;align-items:center;gap:12px;background:linear-gradient(90deg,#121622 0%,#26180d 100%);border:1.5px solid rgba(212,175,55,0.6);border-radius:14px;padding:10px 14px;margin-bottom:8px;'>"
            f"<img src='data:image/png;base64,{cd_badge_b64}' style='height:54px;width:54px;object-fit:contain;border-radius:10px;background:#0b0e14;padding:4px;border:1px solid #d4af37;'/>"
            f"<div style='min-width:0;flex:1;'>"
            f"<div style='display:flex;align-items:center;gap:6px;flex-wrap:wrap;'>"
            f"<span style='background:#7f1d1d;color:#fecaca;border:1px solid #ef4444;border-radius:5px;padding:1px 6px;font-size:9.5px;font-weight:900;'>● LIVE</span>"
            f"<span style='font-size:10px;font-weight:900;color:#e5c158;letter-spacing:0.5px;'>{cd_sub.upper()}</span>"
            f"</div>"
            f"<div style='font-family:\"Bebas Neue\",Cinzel,sans-serif;font-size:28px;letter-spacing:2.2px;color:#fff;line-height:1.05;margin-top:2px;'>{cd_title}</div>"
            f"</div></div>",
            unsafe_allow_html=True,
        )
        if live_notice:
            st.markdown(
                f"<div style='background:linear-gradient(90deg,#3b1212 0%,#1f1610 100%);border:1.5px solid #f59e0b;border-radius:10px;padding:8px 12px;margin-bottom:8px;text-align:center;font-size:12.5px;font-weight:900;color:#fde68a;'>"
                f"📢 {live_notice}"
                f"</div>",
                unsafe_allow_html=True,
            )
        if cd_spon or cd_slogo or cd_ex or cd_hof:
            render_league_branding(cd_lg, "", "", cd_spon, cd_slogo, cd_ex, cd_hof)

        if cd_lg == "GLOBAL":
            card_bouts = [f for f in f_live if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] in ["OPEN", "FINISHED"]]
        else:
            sel_toks = [x.strip() for x in (cd_info.get("selected_fights") or "").split(",") if x.strip()]
            c_ids = {x for x in sel_toks if not x.startswith("DATE:")}
            s_dts = {x.replace("DATE:", "", 1) for x in sel_toks if x.startswith("DATE:")}
            card_bouts = [f for f in f_live if ((f.get("league_scope") or "").upper() == cd_lg or f["id"] in c_ids or ((f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and get_tiered_date_bucket(f.get("lock_time"))[0] in s_dts))]

        card_bouts.sort(key=lambda x: (0 if is_double_points_fight(x) else 1, str(x.get("lock_time") or ""), str(x.get("id") or "")))
        if not card_bouts:
            st.info("No bouts published on this show programme yet.")
        else:
            open_indices = [i for i, b in enumerate(card_bouts) if b["status"] == "OPEN"]
            next_up_idx = open_indices[-1] if (open_indices and len(open_indices) < len(card_bouts)) else None
            mid_break = len(card_bouts) // 2 if len(card_bouts) >= 6 else -1

            for idx, bf in enumerate(card_bouts):
                if idx == mid_break:
                    st.markdown(
                        "<div style='background:linear-gradient(90deg,#1a150b 0%,#261c0d 100%);border:1px dashed rgba(212,175,55,0.55);border-radius:10px;padding:6px 10px;margin:6px 0;text-align:center;font-size:11px;font-weight:800;color:#fde68a;'>"
                        "🛎️ 15-MIN INTERVAL • BAR & RINGSIDE RAFFLE DRAW"
                        "</div>",
                        unsafe_allow_html=True,
                    )
                is_me = is_double_points_fight(bf)
                role_pill = (
                    "<span style='background:#7f1d1d;color:#fde68a;border:1px solid #d4af37;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:900;letter-spacing:0.4px;'>🔥 MAIN EVENT</span>"
                    if is_me else
                    f"<span style='font-size:10.5px;font-weight:800;color:#cbd5e1;letter-spacing:0.4px;'>BOUT {idx + 1}</span>"
                )
                w_cls = re.sub(r"\[2X\]", "", str(bf.get("weight_class") or ""), flags=re.I).strip()
                t_inf = clean_title_text(bf.get("title_info"))
                meta_txt = " • ".join([x for x in [w_cls, t_inf] if x]) or bf.get("event_name", "")
                if bf["status"] == "FINISHED":
                    rnd_s = f" R{bf['actual_round']}" if bf.get("actual_round") else ""
                    st_pill = f"<span style='background:#064e3b;color:#a7f3d0;border:1px solid #10b981;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:900;'>✅ {bf.get('actual_winner', '')} ({bf.get('actual_method', '')}{rnd_s})</span>"
                elif bf["status"] == "CANCELLED":
                    st_pill = "<span style='background:#1f2937;color:#9ca3af;border:1px solid #4b5563;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:800;'>🚫 BOUT OFF</span>"
                elif idx == next_up_idx:
                    st_pill = "<span style='background:#78350f;color:#fde68a;border:1px solid #f59e0b;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:900;'>🔔 NEXT IN RING</span>"
                else:
                    st_pill = f"<span style='background:#121621;color:#cbd5e1;border:1px solid #262d40;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:700;'>⏰ {format_fight_times(bf.get('lock_time'))}</span>"

                st.markdown(
                    f"<div style='background:#0a0d13;border:1px solid #1e2536;border-radius:12px;padding:9px 11px;margin-bottom:7px;'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px;'>"
                    f"{role_pill}{st_pill}"
                    f"</div>"
                    f"<div class='bout-split' style='margin:2px 0 4px 0;'>"
                    f"<div class='corner-red'><div class='corner-tag-r'>🟥 Red Corner</div><div class='fighter-name'>{bf['fighter_a']}</div></div>"
                    f"<div class='vs-badge'>VS</div>"
                    f"<div class='corner-blue'><div class='corner-tag-b'>Blue Corner 🟦</div><div class='fighter-name'>{bf['fighter_b']}</div></div>"
                    f"</div>"
                    f"<div style='font-size:11px;color:#94a3b8;text-align:center;'>{meta_txt}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    live_show_programme()
    card_url = f"{APP_SHARE_URL}/?view=card&league={cd_lg}"
    share_msg = f"🥊 {cd_lg} Fight Night Running Order & Live Results:\n{card_url}"
    nav_c1, nav_c2, nav_c3 = st.columns(3)
    nav_c1.link_button("📲 Share Card", build_whatsapp_url(share_msg), use_container_width=True)
    if nav_c2.button("🥊 Play Predictor", type="primary", use_container_width=True):
        st.query_params.clear()
        if cd_lg != "GLOBAL":
            st.session_state["active_league"] = cd_lg
        st.rerun()
    if nav_c3.button("📺 TV Screen", use_container_width=True):
        st.query_params["view"], st.query_params["league"] = "tv", cd_lg
        st.rerun()
    render_footer()
    st.stop()
if qp_view == "tv":
    tv_lg = qp_league if (qp_league and qp_league in all_leagues) else "GLOBAL"
    tv_info = all_leagues.get(tv_lg, {})
    tv_prize, tv_logo, tv_spon, tv_slogo, tv_ex, tv_hof = unpack_league_branding(tv_info.get("prize_note", ""))
    tv_badge_b64 = tv_logo or get_default_brand_logo_b64()
    tv_code = tv_info.get("invite_code", "") if tv_lg != "GLOBAL" else ""
    tv_join = build_invite_link(tv_lg, tv_code) if (tv_lg != "GLOBAL" and tv_code) else APP_SHARE_URL
    if "tv_sig" not in st.session_state:
        st.session_state["tv_sig"] = get_tv_state_sig(tv_lg)

    t1, t2 = st.columns([4.5, 1])
    tv_title = f"FINAL BELL • {tv_lg}" if tv_lg != "GLOBAL" else "FINAL BELL"
    t1.markdown(
        f"<div style='display:flex;align-items:center;gap:14px;background:linear-gradient(90deg,#121622 0%,#1f1910 100%);border:1px solid rgba(212,175,55,0.55);border-radius:14px;padding:10px 16px;margin-bottom:8px;'>"
        f"<img src='data:image/png;base64,{tv_badge_b64}' style='height:54px;width:54px;object-fit:contain;border-radius:10px;background:#0b0e14;padding:4px;border:1px solid #d4af37;'/>"
        f"<div style='min-width:0;'>"
        f"<div style='display:flex;align-items:center;gap:8px;'><span style='background:#7f1d1d;color:#fecaca;border:1px solid #ef4444;border-radius:6px;padding:1px 7px;font-size:10px;font-weight:900;letter-spacing:0.6px;'>● LIVE STANDINGS</span><span style='color:#94a3b8;font-size:11px;font-weight:700;'>AUTO-UPDATES RINGSIDE</span></div>"
        f"<div style='font-family:\"Bebas Neue\",Cinzel,sans-serif;font-size:30px;letter-spacing:2.5px;color:#e5c158;line-height:1.1;margin-top:3px;'>{tv_title}</div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )
    if t2.button("✖ Exit TV", use_container_width=True):
        st.query_params.clear()
        st.rerun()

    @st.fragment(run_every=8)
    def tv_live_board():
        new_sig = get_tv_state_sig(tv_lg)
        if new_sig and new_sig != st.session_state.get("tv_sig"):
            st.session_state["tv_sig"] = new_sig
            clear_db_cache()
            st.rerun()
        f_live, l_live, p_live = load_data()
        f_map = {x["id"]: x for x in f_live}
        if tv_spon or tv_slogo or tv_ex or tv_hof:
            render_league_branding(tv_lg, "", "", tv_spon, tv_slogo, tv_ex, tv_hof)
        board = {m: {"Player": m, "Winners": 0, "Exact": 0, "Points": 0} for m in (get_league_roster(tv_lg, l_live, p_live) if tv_lg != "GLOBAL" else [])}
        for p in p_live:
            p_lg = (p.get("league_code") or "GLOBAL").strip().upper()
            f_obj = f_map.get(p["fight_id"], {})
            if p_lg != tv_lg and not (tv_lg == "GLOBAL" and (f_obj.get("league_scope") or "GLOBAL").upper() == "GLOBAL"):
                continue
            ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
            board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact": 0, "Points": 0})
            if f_obj and (f_obj.get("status") or "").upper() == "FINISHED":
                pts, ex = calculate_fight_points(p, f_obj)
                board[ek]["Points"] += pts
                board[ek]["Exact"] += 1 if ex else 0
                board[ek]["Winners"] += 1 if pts > 0 else 0
        col_l, col_r = st.columns([2.5, 1])
        with col_l:
            if board:
                df_tv = pd.DataFrame(list(board.values())).sort_values(by=["Points", "Exact", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
                sc_list = [tuple(df_tv.loc[i, ["Points", "Exact", "Winners"]]) for i in range(len(df_tv))]
                for idx, r in df_tv.head(10).iterrows():
                    first_i = sc_list.index(sc_list[idx])
                    is_tie = sc_list.count(sc_list[idx]) > 1
                    rk_lbl = ("👑 #1" if first_i == 0 and r["Points"] > 0 else (f"T-#{first_i+1}" if is_tie else f"#{first_i+1}"))
                    bg = "linear-gradient(90deg,#2c210a 0%,#18140c 100%)" if first_i == 0 and r["Points"] > 0 else ("#131926" if idx % 2 == 0 else "#0d111a")
                    bd = "#d4af37" if first_i == 0 and r["Points"] > 0 else "#222b3d"
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;align-items:center;background:{bg};border:1.5px solid {bd};border-radius:12px;padding:9px 16px;margin-bottom:6px;'>"
                        f"<div style='display:flex;align-items:center;gap:12px;min-width:0;'>"
                        f"<span style='font-size:18px;font-weight:900;color:#e5c158;min-width:48px;'>{rk_lbl}</span>"
                        f"<div style='min-width:0;'><div style='font-size:20px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{r['Player']}</div>"
                        f"<div style='font-size:11.5px;color:#94a3b8;font-weight:600;'>🎯 {r['Exact']} Exact • ✅ {r['Winners']} Wins</div></div>"
                        f"</div>"
                        f"<div style='font-size:23px;font-weight:900;color:#e5c158;background:#090c12;border:1px solid rgba(212,175,55,0.4);border-radius:9px;padding:4px 12px;'>{r['Points']} <span style='font-size:12px;color:#cbd5e1;'>PTS</span></div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
            else:
                st.info("Scan the QR code to lock in the first picks!")
        with col_r:
            st.markdown("<div style='background:#0b0e14;border:1.5px solid rgba(212,175,55,0.5);border-radius:14px;padding:12px;text-align:center;'><div style='font-size:12px;font-weight:900;color:#e5c158;letter-spacing:0.5px;margin-bottom:8px;'>📱 SCAN TO PLAY FREE</div>", unsafe_allow_html=True)
            st.image(generate_qr_png_bytes(tv_join, tv_badge_b64), use_container_width=True)
            if tv_code:
                st.markdown(f"<div style='background:#151b28;border:1px solid #2d3748;border-radius:8px;padding:6px;margin-top:8px;font-size:13px;color:#fff;'>🔑 Code: <strong style='color:#e5c158;'>{tv_code}</strong></div>", unsafe_allow_html=True)
            if tv_prize:
                st.markdown(f"<div style='background:#241b0b;border:1px solid #d4af37;border-radius:8px;padding:7px;margin-top:8px;font-size:12.5px;color:#fde68a;font-weight:700;'>🏆 {tv_prize}</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    tv_live_board()
    st.stop()

def _ensure_user_registered(username, packed_pw, target_lg, is_new_user=False):
    if not supabase or not username:
        return
    if "GLOBAL" in str(target_lg).upper():
        if "GLOBAL" in all_leagues:
            record_league_member("GLOBAL", username, all_leagues, packed_pw)
        else:
            supabase.table("leagues").insert({
                "league_name": "GLOBAL", "invite_code": "PRO", "creator_username": "SYSTEM",
                "selected_fights": "", "prize_note": "", "members": f"AUTH:{username}:{packed_pw}",
            }).execute()
            clear_db_cache()
    else:
        record_league_member(target_lg, username, all_leagues, packed_pw)
    if is_new_user:
        send_admin_alert_email(
            f"🥊 New Player Signed Up: {username}",
            f"Player: {username}\nLeague: {target_lg}\nTime (UK): {datetime.now(ZoneInfo('Europe/London')).strftime('%a %d %b %Y %H:%M')}",
        )

@st.dialog("🔒 Lock In Your Picks")
def quick_auth_modal(pending_rows, target_lg, target_inv, logo_b64=""):
    st.caption(f"Locking in **{len(pending_rows)}** pick(s) for **{target_lg}** • 100% Free")
    with st.form("quick_save_modal_form"):
        u_in = st.text_input("Nickname (3–20 chars)", placeholder="e.g. RingKing99").strip()
        p_in = st.text_input("PIN / Password (4+ chars)", type="password", placeholder="Used to log in & edit picks").strip()
        r_in = st.text_input("Recovery Word (Optional)", placeholder="e.g. favourite boxer").strip()
        if st.form_submit_button("✅ Confirm & Lock In", type="primary", use_container_width=True):
            canon_u, saved_pins = find_existing_nickname(u_in, all_picks, all_leagues)
            if not is_clean_name(u_in):
                st.error("⚠️ Use 3–20 letters, numbers, spaces, or underscores.")
            elif len(p_in) < 4:
                st.error("⚠️ PIN must be at least 4 characters.")
            elif canon_u and not check_pw(p_in, saved_pins):
                st.error(f"🔒 **{canon_u}** is taken — enter its PIN or pick a new nickname.")
            else:
                final_u = canon_u or u_in
                packed_pw = (saved_pins[0] if (canon_u and saved_pins) else pack_pin_and_recovery(p_in, r_in))
                for row in pending_rows:
                    row["username"], row["pin"] = final_u, packed_pw
                if supabase:
                    supabase.table("picks").upsert(pending_rows, on_conflict="username,fight_id,league_code").execute()
                    _ensure_user_registered(final_u, packed_pw, target_lg, is_new_user=(not canon_u))
                    clear_db_cache()
                st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = final_u, p_in, target_lg, target_inv, True
                st.session_state["confirm_popup"] = {"player": final_u, "league": target_lg, "invite": target_inv, "picks": pending_rows, "logo": logo_b64}
                st.session_state["next_tab"] = "📋 Slip"
                st.rerun()

invited_lg = all_leagues.get(qp_league) if (qp_league and qp_league != "GLOBAL" and qp_league in all_leagues and qp_code == all_leagues[qp_league].get("invite_code", "").upper()) else None
if invited_lg and not st.session_state.get("active_league"):
    st.session_state["active_league"], st.session_state["active_invite"] = qp_league, qp_code

is_logged_in = bool(st.session_state.get("profile_confirmed") and st.session_state.get("active_user"))
active_user = st.session_state.get("active_user", "")
active_league = st.session_state.get("active_league", "GLOBAL")

logo_b64 = get_default_brand_logo_b64()
st.markdown(
    f"<div style='display:flex;align-items:center;justify-content:center;gap:14px;background:linear-gradient(90deg,#0b0e14 0%,#1c160d 50%,#0b0e14 100%);border:1.5px solid rgba(212,175,55,0.55);border-radius:14px;padding:10px 16px;margin-bottom:8px;'>"
    f"<img src='data:image/png;base64,{logo_b64}' style='height:48px;width:48px;object-fit:contain;border-radius:10px;border:1px solid #d4af37;background:#090c12;padding:3px;'/>"
    f"<div style='font-family:\"Bebas Neue\",Cinzel,sans-serif;font-size:40px;font-weight:400;letter-spacing:3.5px;line-height:1;background:linear-gradient(180deg,#fff7d6 0%,#e5c158 55%,#b8860b 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;'>"
    f"FINAL BELL"
    f"</div></div>",
    unsafe_allow_html=True,
)

if not is_logged_in:
    if st.button("🔓 Log In / Register", use_container_width=True):
        st.session_state["next_tab"] = "📋 Slip"
        st.rerun()
else:
    u_bar1, u_bar2 = st.columns([2.6, 1.2])
    u_bar1.markdown(
        f"<div style='background:#0b0e14;border:1px solid rgba(212,175,55,0.45);border-radius:10px;padding:7px 12px;font-size:12.5px;font-weight:800;color:#e5c158;'>"
        f"🥊 {active_user} <span style='color:#94a3b8;font-weight:600;'>• {active_league}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )
    if u_bar2.button("🚪 Log Out", use_container_width=True):
        st.session_state["profile_confirmed"] = False
        st.session_state["next_tab"] = "🥊 Card"
        st.rerun()

TABS = ["🥊 Card", "📋 Slip", "🏆 Table", "🏟️ Host"]
if "next_tab" in st.session_state:
    st.session_state["nav_tab"] = st.session_state.pop("next_tab")
if "nav_tab" not in st.session_state or st.session_state["nav_tab"] not in TABS:
    st.session_state["nav_tab"] = "🥊 Card"
current_tab = st.session_state["nav_tab"]
nav_cols = st.columns(4)
for idx, t_lbl in enumerate(TABS):
    if nav_cols[idx].button(t_lbl, key=f"top_nav_{idx}", type="primary" if current_tab == t_lbl else "secondary", use_container_width=True):
        st.session_state["nav_tab"] = t_lbl
        st.rerun()
if current_tab == "🥊 Card":
    if is_logged_in:
        u_lgs = get_user_local_leagues(active_user, all_picks, all_leagues)
        sw_codes = ["GLOBAL"] + u_lgs + ([active_league] if active_league not in (["GLOBAL"] + u_lgs) else [])
        if len(sw_codes) > 1:
            sw_lbls = [("🌍 Main Pro" if c == "GLOBAL" else f"🏠 {c}") for c in sw_codes]
            cur_lbl = "🌍 Main Pro" if active_league == "GLOBAL" else f"🏠 {active_league}"
            picked_lg = st.pills("Predictor:", sw_lbls, default=cur_lbl, key="card_lg_sw", label_visibility="collapsed")
            if picked_lg and picked_lg != cur_lbl:
                new_lg = "GLOBAL" if picked_lg == "🌍 Main Pro" else picked_lg.replace("🏠 ", "").strip()
                st.session_state["active_league"], st.session_state["active_invite"] = new_lg, all_leagues.get(new_lg, {}).get("invite_code", "")
                st.rerun()
    lg_info = all_leagues.get(active_league, {})
    inv_code = lg_info.get("invite_code", "") if active_league != "GLOBAL" else ""
    lg_prize, lg_logo, lg_spon, lg_slogo, lg_ex, lg_hof = unpack_league_branding(lg_info.get("prize_note", ""))

    if active_league == "GLOBAL":
        render_concierge_setup_box(all_leagues, key_prefix="card_top", show_banner=True)
        st.caption(f"🌍 **Main Pro Card** • {'Player: **' + active_user + '**' if is_logged_in else 'Tap winners below (No login needed to browse)'}")
    else:
        st.caption(f"🏠 **League: {active_league}** • {'Player: **' + active_user + '**' if is_logged_in else 'Invited Guest — Tap picks below!'}")

    if active_league != "GLOBAL" and (lg_logo or lg_prize or lg_spon or lg_slogo or lg_ex or lg_hof):
        render_league_branding(active_league, lg_prize, lg_logo, lg_spon, lg_slogo, lg_ex, lg_hof)

    if active_league == "GLOBAL":
        pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
        avail_fights = [f for f in pro_fights if f["status"] == "OPEN" and not is_locked(f["lock_time"])] + [f for f in pro_fights if f["status"] in ["FINISHED", "CANCELLED"]]
    else:
        sel_toks = [x.strip() for x in (lg_info.get("selected_fights") or "").split(",") if x.strip()]
        c_ids = {x for x in sel_toks if not x.startswith("DATE:")}
        s_dts = {x.replace("DATE:", "", 1) for x in sel_toks if x.startswith("DATE:")}
        avail_fights = [f for f in all_fights if ((f.get("league_scope") or "").upper() == active_league or f["id"] in c_ids or ((f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and get_tiered_date_bucket(f.get("lock_time"))[0] in s_dts))]

    if not avail_fights:
        st.info("No fights scheduled on this card yet.")
    else:
        user_picks = {p["fight_id"]: p for p in all_picks if is_logged_in and p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == active_league}
        global_picks = {p["fight_id"]: p for p in all_picks if is_logged_in and p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == "GLOBAL"}
        if is_logged_in and active_league != "GLOBAL":
            copyable = [gp for fid, gp in global_picks.items() if fid in {x["id"] for x in avail_fights if x["status"] == "OPEN" and not is_locked(x["lock_time"])} and fid not in user_picks]
            if copyable and st.button(f"📋 Copy My {len(copyable)} Main Pro Pick(s) Into {active_league}", use_container_width=True):
                for gp in copyable:
                    fr = fight_lookup[gp["fight_id"]]
                    st.session_state[f"w_{active_league}_{gp['fight_id']}"] = f"🟥 {gp['pick_winner']}" if gp["pick_winner"] == fr["fighter_a"] else (f"🟦 {gp['pick_winner']}" if gp["pick_winner"] == fr["fighter_b"] else "🤝 Draw")
                    if gp.get("pick_method") in ["KO/TKO", "Decision"]:
                        st.session_state[f"m_{active_league}_{gp['fight_id']}"] = "💥 KO/TKO (+3)" if gp["pick_method"] == "KO/TKO" else "📋 Decision (+3)"
                    gc = round_num_to_group_code(gp.get("pick_round"))
                    if gc:
                        st.session_state[f"r_{active_league}_{gp['fight_id']}"] = ROUND_GROUP_PILLS[0] if gc == 2 else (ROUND_GROUP_PILLS[2] if gc == 10 else ROUND_GROUP_PILLS[1])
                st.rerun()
        d_groups = {}
        for item in avail_fights:
            bk, bl, _ = get_tiered_date_bucket(item.get("lock_time"))
            d_groups.setdefault(bk, {"label": bl, "fights": []})["fights"].append(item)
        now_uk = datetime.now(ZoneInfo("Europe/London"))
        cur_ym = f"M-{now_uk.strftime('%Y-%m')}"
        today_dk = f"D-{now_uk.strftime('%Y-%m-%d')}"
        s_dkeys = sorted(d_groups.keys(), key=lambda k: (0 if k.startswith("M-") and k < cur_ym else (1 if k.startswith("D-") else (2 if k.startswith("M-") else 3)), k))
        def_dk = next((k for k in s_dkeys if (k.startswith("D-") and k >= today_dk) or (k.startswith("M-") and k >= cur_ym) or k.startswith("Y-")), s_dkeys[-1])
        d_opts = [f"{d_groups[k]['label']} ({len(d_groups[k]['fights'])})" for k in s_dkeys]
        d_map = {f"{d_groups[k]['label']} ({len(d_groups[k]['fights'])})": k for k in s_dkeys}
        jump_sub_date = None
        if "jump_date_dk" in st.session_state:
            jd = st.session_state.pop("jump_date_dk")
            if jd in d_groups:
                def_dk = jd
                st.session_state[f"dp_{active_league}"] = next((o for o in d_opts if d_map[o] == def_dk), d_opts[0])
            if "jump_exact_day" in st.session_state:
                jump_sub_date = st.session_state.pop("jump_exact_day")

        chosen_d = st.pills("Date:", d_opts, default=next((o for o in d_opts if d_map[o] == def_dk), d_opts[0]), key=f"dp_{active_league}", label_visibility="collapsed") or d_opts[0]
        sel_bucket = d_map[chosen_d]
        vis_fights = d_groups[sel_bucket]["fights"]

        if sel_bucket.startswith(("Y-", "M-")):
            sub_days = {}
            for vf in vis_fights:
                try:
                    dt_u = datetime.fromisoformat(str(vf["lock_time"]).replace(" ", "T").replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London"))
                    sk, sl = dt_u.strftime("%Y-%m-%d"), dt_u.strftime("%a %d %b")
                except Exception:
                    sk, sl = "9999-12-31", "TBD"
                sub_days.setdefault(sk, {"label": sl, "fights": []})["fights"].append(vf)
            if len(sub_days) > 1:
                sk_sorted = sorted(sub_days.keys())
                sub_opts = [f"📆 {sub_days[k]['label']} ({len(sub_days[k]['fights'])})" for k in sk_sorted]
                sub_map = {f"📆 {sub_days[k]['label']} ({len(sub_days[k]['fights'])})": k for k in sk_sorted}
                if jump_sub_date and jump_sub_date in sub_days:
                    st.session_state[f"subdp_{active_league}_{sel_bucket}"] = next((o for o in sub_opts if sub_map[o] == jump_sub_date), sub_opts[0])
                chosen_sub = st.pills("Sub-date:", sub_opts, default=sub_opts[0], key=f"subdp_{active_league}_{sel_bucket}", label_visibility="collapsed") or sub_opts[0]
                vis_fights = sub_days[sub_map[chosen_sub]]["fights"]

        open_vis = [vf for vf in vis_fights if vf["status"] == "OPEN" and not is_locked(vf["lock_time"])]
        done_cnt = sum(1 for vf in open_vis if st.session_state.get(f"w_{active_league}_{vf['id']}") is not None or vf["id"] in user_picks)
        pct_bar = int((done_cnt / len(open_vis)) * 100) if open_vis else 100
        st.markdown(f"<div style='display:flex;align-items:center;justify-content:space-between;gap:10px;background:#0b0e14;border:1px solid #1e2536;border-radius:10px;padding:6px 10px;margin:4px 0;'><span style='font-size:11.5px;font-weight:800;color:#e5c158;white-space:nowrap;'>📊 {done_cnt}/{len(open_vis)} Picked</span><div style='flex:1;height:6px;background:#1e293b;border-radius:99px;overflow:hidden;'><div style='width:{pct_bar}%;height:100%;background:linear-gradient(90deg,#b91c1c,#d4af37);'></div></div></div>", unsafe_allow_html=True)
        f_view = st.segmented_control("Show:", ["All", "🆕 Unpicked"], default="All", key=f"fv_{active_league}", label_visibility="collapsed") or "All"
        shown_fights = [vf for vf in vis_fights if vf["id"] not in user_picks and vf["status"] == "OPEN" and not is_locked(vf["lock_time"])] if f_view.startswith("🆕") else vis_fights

        if open_vis:
            tc1, tc2 = st.columns(2)
            if tc1.button("🎲 Randomise Open", use_container_width=True):
                for vf in open_vis:
                    st.session_state[f"w_{active_league}_{vf['id']}"] = random.choice([f"🟥 {vf['fighter_a']}", f"🟦 {vf['fighter_b']}"])
                    st.session_state[f"m_{active_league}_{vf['id']}"] = random.choice(["💥 KO/TKO (+3)", "📋 Decision (+3)"])
                    st.session_state[f"r_{active_league}_{vf['id']}"] = random.choice(ROUND_GROUP_PILLS)
                st.rerun()
            if tc2.button("🧹 Clear Unsaved", use_container_width=True):
                for vf in open_vis:
                    if vf["id"] not in user_picks:
                        st.session_state[f"w_{active_league}_{vf['id']}"] = None
                st.rerun()

        rows_to_save = []
        for f in shown_fights:
            locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
            ex_pick = user_picks.get(f["id"], {})
            with st.container(border=True):
                b1, b2 = st.columns([2.8, 1.5])
                b1.caption(f"🏟️ {f['event_name']} • **{format_fight_times(f['lock_time'])}**")
                u_tag = "<span class='badge-pill' style='background:#3b240b; color:#f3d98b; border:1px solid #d4af37; margin-right:4px;'>🆕 UNPICKED</span>" if (not locked and not ex_pick) else ""
                b2.markdown(f"<div style='text-align:right;'>{u_tag}{get_countdown_badge(f['lock_time'], f['status'])}</div>", unsafe_allow_html=True)

                red_odds_sub, blue_odds_sub = get_split_fighter_odds(f["fighter_a"], f["fighter_b"], live_odds) if not locked else ("", "")
                st.markdown(f"<div class='bout-split'><div class='corner-red'><div class='corner-tag-r'>🟥 Red Corner</div><div class='fighter-name'>{f['fighter_a']}</div>{red_odds_sub}</div><div class='vs-badge'>VS</div><div class='corner-blue'><div class='corner-tag-b'>Blue Corner 🟦</div><div class='fighter-name'>{f['fighter_b']}</div>{blue_odds_sub}</div></div>", unsafe_allow_html=True)

                w_cls = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", f.get("weight_class") or "", flags=re.IGNORECASE).strip()
                t_inf = clean_title_text(f.get("title_info"))
                is_2x = is_double_points_fight(f)
                if w_cls or t_inf or is_2x:
                    badges = ("<span class='badge-pill' style='background:#7f1d1d; color:#fde68a; border:1px solid #d4af37; margin-right:5px;'>🔥 2X MAIN EVENT</span>" if is_2x else "") + (f"<span class='badge-pill' style='background:#121621; color:#e2e8f0; border:1px solid #262d40; margin-right:5px;'>⚖️ {w_cls}</span>" if w_cls else "") + (f"<span class='badge-pill' style='background:#291f0d; color:#f3d98b; border:1px solid #d4af37;'>🏆 {t_inf}</span>" if t_inf else "")
                    st.markdown(f"<div style='margin-bottom:4px;'>{badges}</div>", unsafe_allow_html=True)

                render_crowd_bar(f, all_picks)

                if locked:
                    if ex_pick:
                        pts = calculate_fight_points(ex_pick, f)[0]
                        st.write(f"Your Pick: **{ex_pick['pick_winner']}** ({ex_pick.get('pick_method', '')}) {'• **+' + str(pts) + ' pts**' if f['status'] == 'FINISHED' else ''}")
                    if f["status"] == "FINISHED":
                        st.success(f"Result: **{f['actual_winner']}** ({f.get('actual_method', '')} {f.get('actual_round') or ''})")
                    elif f["status"] == "CANCELLED":
                        st.info("🚫 Bout Cancelled (0 pts)")
                    else:
                        st.warning("🔒 Ringwalk reached — picks locked!")
                else:
                    oa, od, ob = f"🟥 {f['fighter_a']}", "🤝 Draw", f"🟦 {f['fighter_b']}"
                    ex_w = ex_pick.get("pick_winner", "")
                    def_w = oa if ex_w == f["fighter_a"] else (ob if ex_w == f["fighter_b"] else (od if ex_w == "Draw" else None))
                    sel_w = st.segmented_control("1️⃣ Winner (+5 pts):", [oa, od, ob], default=def_w, key=f"w_{active_league}_{f['id']}")
                    if sel_w:
                        pw = "Draw" if sel_w == od else (f["fighter_a"] if sel_w == oa else f["fighter_b"])
                        if pw == "Draw":
                            pm, pr = "Draw", None
                        else:
                            m_opts = ["💥 KO/TKO (+3)", "📋 Decision (+3)"]
                            def_m = m_opts[1] if ex_pick.get("pick_method") == "Decision" else m_opts[0]
                            sel_m = st.segmented_control("2️⃣ Method:", m_opts, default=def_m, key=f"m_{active_league}_{f['id']}") or def_m
                            pm = "Decision" if sel_m.startswith("📋") else "KO/TKO"
                            if pm == "KO/TKO":
                                egc = round_num_to_group_code(ex_pick.get("pick_round"))
                                def_r = ROUND_GROUP_PILLS[0] if egc == 2 else (ROUND_GROUP_PILLS[2] if egc == 10 else ROUND_GROUP_PILLS[1])
                                sel_r = st.segmented_control("3️⃣ Stoppage Round (+5 pts):", ROUND_GROUP_PILLS, default=def_r, key=f"r_{active_league}_{f['id']}") or def_r
                                pr = 2 if sel_r.startswith("⚡") else (6 if sel_r.startswith("🔥") else 10)
                            else:
                                pr = None
                        rows_to_save.append({"username": active_user, "pin": pack_pin_and_recovery(st.session_state.get("active_pw", "")) if is_logged_in else "", "league_code": active_league, "league_pin": inv_code, "fight_id": f["id"], "pick_winner": pw, "pick_method": pm, "pick_round": pr})
        if open_vis:
            btn_lbl = f"🔒 Lock In {len(rows_to_save)} Pick(s)" if is_logged_in else f"🔒 Lock In {len(rows_to_save)} Pick(s) (Set PIN)"
            if st.button(btn_lbl, type="primary", use_container_width=True, disabled=(len(rows_to_save) == 0)):
                if is_logged_in and supabase:
                    supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id,league_code").execute()
                    clear_db_cache()
                    st.session_state["confirm_popup"] = {"player": active_user, "league": active_league, "invite": inv_code, "picks": rows_to_save, "logo": lg_logo}
                    st.session_state["next_tab"] = "📋 Slip"
                    st.rerun()
                else:
                    quick_auth_modal(rows_to_save, active_league, inv_code, lg_logo)
elif current_tab == "📋 Slip":
    if "confirm_popup" in st.session_state:
        pop = st.session_state.pop("confirm_popup")
        show_confirmation_modal(pop["player"], pop["league"], pop["picks"], fight_lookup, pop.get("invite", ""), pop.get("logo", ""))

    if not is_logged_in:
        auth_mode = st.segmented_control("Account:", ["🔓 Log In", "🆕 Register"], default="🔓 Log In", key="slip_auth_mode", label_visibility="collapsed") or "🔓 Log In"
        if auth_mode.startswith("🔓"):
            st.caption("💡 Enter your Nickname & PIN to open your slip (or type a brand-new nickname to auto-register).")
            with st.form("slip_login_form"):
                c1, c2 = st.columns(2)
                lu = c1.text_input("Nickname", placeholder="e.g. RingKing99").strip()
                lp = c2.text_input("PIN / Password (4+ chars)", type="password").strip()
                if st.form_submit_button("✅ Log In / Enter My Slip", type="primary", use_container_width=True):
                    canon_u, saved_pins = find_existing_nickname(lu, all_picks, all_leagues)
                    if not is_clean_name(lu) or len(lp) < 4:
                        st.error("⚠️ Enter a valid nickname (3+ chars) and PIN (4+ chars).")
                    elif canon_u and not check_pw(lp, saved_pins):
                        st.error(f"🔒 Incorrect PIN for **{canon_u}**.")
                    else:
                        final_u = canon_u or lu
                        if not canon_u:
                            _ensure_user_registered(final_u, pack_pin_and_recovery(lp), active_league, is_new_user=True)
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["profile_confirmed"], st.session_state["next_tab"] = final_u, lp, True, "📋 Slip"
                        st.rerun()
        else:
            st.caption("🆕 Create your free player account & set an optional Recovery Word in case you forget your PIN.")
            with st.form("slip_register_form"):
                rc1, rc2 = st.columns(2)
                reg_u = rc1.text_input("Choose Nickname (3–20 chars)", placeholder="e.g. RingKing99").strip()
                reg_p = rc2.text_input("Choose PIN / Password (4+ chars)", type="password").strip()
                reg_r = st.text_input("Recovery Word (Optional — resets forgotten PIN)", placeholder="e.g. favourite boxer").strip()
                if st.form_submit_button("🆕 Create Free Account", type="primary", use_container_width=True):
                    canon_u, _ = find_existing_nickname(reg_u, all_picks, all_leagues)
                    if not is_clean_name(reg_u):
                        st.error("⚠️ Use 3–20 letters, numbers, spaces, or underscores.")
                    elif len(reg_p) < 4:
                        st.error("⚠️ PIN must be at least 4 characters.")
                    elif canon_u:
                        st.error(f"⚠️ **{canon_u}** is already taken! Switch to **🔓 Log In** or choose a different nickname.")
                    else:
                        _ensure_user_registered(reg_u, pack_pin_and_recovery(reg_p, reg_r), active_league, is_new_user=True)
                        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["profile_confirmed"], st.session_state["next_tab"] = reg_u, reg_p, True, "📋 Slip"
                        st.rerun()

        with st.expander("🔑 Forgot Nickname or Reset Password?", expanded=False):
            sq = st.text_input("Search Nickname (min 2 letters):", key="find_nick_in").strip()
            if len(sq) >= 2:
                found_u = sorted({p["username"] for p in all_picks if sq.lower() in p["username"].lower()})
                if found_u:
                    st.success("Matching nicknames: " + ", ".join(found_u[:12]))
                else:
                    st.info("No matches found.")
            with st.form("reset_pw_form"):
                r1, r2 = st.columns(2)
                ru = r1.text_input("Exact Nickname").strip()
                rw = r2.text_input("Recovery Word", type="password").strip()
                npw = st.text_input("New PIN / Password (4+ chars)", type="password").strip()
                if st.form_submit_button("Reset Password Now", use_container_width=True):
                    cu, pins = find_existing_nickname(ru, all_picks, all_leagues)
                    if not cu or len(npw) < 4 or not has_recovery_set(pins) or not check_recovery_word(rw, pins):
                        st.error("🔒 Could not verify nickname or recovery word (or no recovery word set).")
                    else:
                        update_user_credentials_everywhere(cu, pack_pin_and_recovery(npw, rw), all_leagues)
                        st.success("✅ Password updated! Log in above.")
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == active_league]
        p_sum = compute_player_summary(my_rows, fight_lookup)
        acc_str = f"{p_sum['acc']}%" if p_sum["scored"] else "—"
        st.markdown(
            f"<div style='display:grid;grid-template-columns:repeat(4,1fr);gap:6px;background:#0b0e14;border:1px solid rgba(212,175,55,0.4);border-radius:12px;padding:7px 6px;margin-bottom:6px;text-align:center;'>"
            f"<div><div style='font-size:10px;color:#94a3b8;font-weight:700;'>🏆 PTS</div><div style='font-size:17px;font-weight:900;color:#e5c158;'>{p_sum['pts']}</div></div>"
            f"<div><div style='font-size:10px;color:#94a3b8;font-weight:700;'>🎯 EXACT</div><div style='font-size:17px;font-weight:900;color:#fff;'>{p_sum['exact']}</div></div>"
            f"<div><div style='font-size:10px;color:#94a3b8;font-weight:700;'>📈 WIN %</div><div style='font-size:17px;font-weight:900;color:#fff;'>{acc_str}</div></div>"
            f"<div><div style='font-size:10px;color:#94a3b8;font-weight:700;'>🔥 STREAK</div><div style='font-size:17px;font-weight:900;color:#f87171;'>{p_sum['streak']}x</div></div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        with st.expander("🛡️ Recovery Word & League Settings", expanded=False):
            with st.form("set_rec_form"):
                new_rec = st.text_input("Set / Update Recovery Word", placeholder="e.g. favourite boxer").strip()
                if st.form_submit_button("💾 Save Recovery Word") and len(new_rec) >= 2:
                    update_user_credentials_everywhere(active_user, pack_pin_and_recovery(st.session_state.get("active_pw", ""), new_rec), all_leagues)
                    st.success("✅ Recovery word saved!")
            if active_league != "GLOBAL" and all_leagues.get(active_league, {}).get("creator_username", "").lower() != active_user.lower():
                if st.button(f"🚪 Leave {active_league} League", use_container_width=True):
                    leave_local_league(active_league, active_user, all_leagues)
                    st.session_state["active_league"] = "GLOBAL"
                    st.rerun()

        if not my_rows:
            st.info("No picks locked in for this card yet — tap **🥊 Card** to make your picks!")
        else:
            open_rows, fin_rows = [], []
            for p_row in my_rows:
                f_it = fight_lookup.get(p_row["fight_id"])
                if not f_it:
                    continue
                if (f_it.get("status") or "").upper() in ["FINISHED", "CANCELLED"]:
                    fin_rows.append((p_row, f_it))
                else:
                    open_rows.append((p_row, f_it))

            open_rows.sort(key=lambda pair: (1 if is_locked(pair[1].get("lock_time")) else 0, str(pair[1].get("lock_time") or "")))
            fin_rows.sort(key=lambda pair: str(pair[1].get("lock_time") or ""), reverse=True)

            s_opts = [f"⏳ Open ({len(open_rows)})", f"✅ Finished ({len(fin_rows)})"]
            def_s = s_opts[0] if open_rows else s_opts[1]
            slip_view = st.segmented_control("Slip View:", s_opts, default=def_s, key=f"sv_{active_league}", label_visibility="collapsed") or def_s

            if slip_view.startswith("⏳"):
                if not open_rows:
                    st.info("No open picks right now — tap **🥊 Card** to pick upcoming bouts!")
                for p, f in open_rows:
                    r_txt = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                    if not is_locked(f.get("lock_time")):
                        c_info, c_btn = st.columns([3.8, 1.0])
                        c_info.markdown(
                            f"<div style='background:#0a0d13;border:1px solid #1d4ed8;border-radius:8px;padding:4px 9px;line-height:1.25;'>"
                            f"<div style='font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{f['fighter_a']} vs {f['fighter_b']}</div>"
                            f"<div style='font-size:11px;color:#cbd5e1;'>Pick: <strong style='color:#f3d98b;'>{p['pick_winner']}</strong> ({p.get('pick_method', '')}){r_txt}</div>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                        if c_btn.button("✏️ Edit", key=f"ed_slip_{p['fight_id']}", use_container_width=True):
                            bk, _, _ = get_tiered_date_bucket(f.get("lock_time"))
                            st.session_state["jump_date_dk"] = bk
                            st.session_state["jump_exact_day"] = str(f.get("lock_time") or "")[:10]
                            st.session_state["next_tab"] = "🥊 Card"
                            st.rerun()
                    else:
                        st.markdown(
                            f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;background:#0a0d13;border:1px solid #1e2536;border-radius:8px;padding:5px 9px;margin-bottom:4px;line-height:1.25;'>"
                            f"<div style='min-width:0;'><div style='font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{f['fighter_a']} vs {f['fighter_b']}</div>"
                            f"<div style='font-size:11px;color:#cbd5e1;'>Pick: <strong style='color:#f3d98b;'>{p['pick_winner']}</strong> ({p.get('pick_method', '')}){r_txt}</div></div>"
                            f"<span style='flex-shrink:0;background:#291d0b;color:#fde68a;border:1px solid #b45309;border-radius:6px;padding:2px 7px;font-size:11px;font-weight:800;'>🔒 Locked</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
            else:
                if not fin_rows:
                    st.info("No finished bouts on your slip yet — points appear here as fights end!")
                for p, f in fin_rows:
                    r_txt = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                    if f["status"] == "FINISHED":
                        pts_val = calculate_fight_points(p, f)[0]
                        bg_b, fg_b, bd_b, st_txt = ("#064e3b", "#a7f3d0", "#10b981", f"+{pts_val} pts") if pts_val > 0 else ("#1f1618", "#fca5a5", "#7f1d1d", "0 pts")
                        res_lbl = f" • Result: {f.get('actual_winner', '')} ({f.get('actual_method', '')})"
                    else:
                        bg_b, fg_b, bd_b, st_txt, res_lbl = "#1f2937", "#9ca3af", "#4b5563", "🚫 Void", ""
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;background:#0a0d13;border:1px solid #1e2536;border-radius:8px;padding:5px 9px;margin-bottom:4px;line-height:1.25;'>"
                        f"<div style='min-width:0;'><div style='font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{f['fighter_a']} vs {f['fighter_b']}</div>"
                        f"<div style='font-size:11px;color:#cbd5e1;'>Pick: <strong style='color:#f3d98b;'>{p['pick_winner']}</strong> ({p.get('pick_method', '')}){r_txt}<span style='color:#94a3b8;'>{res_lbl}</span></div></div>"
                        f"<span style='flex-shrink:0;background:{bg_b};color:{fg_b};border:1px solid {bd_b};border-radius:6px;padding:2px 7px;font-size:11px;font-weight:800;'>{st_txt}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            inv_c = all_leagues.get(active_league, {}).get("invite_code", "")
            s_txt = build_share_slip_text(active_user, active_league, my_rows, fight_lookup, inv_c)
            s_lnk = build_invite_link(active_league, inv_c) if (active_league != "GLOBAL" and inv_c) else APP_SHARE_URL
            sx, sfb, stg = build_social_urls(s_txt, s_lnk)
            b1, b2, b3, b4 = st.columns(4)
            b1.link_button("📲 WhatsApp", build_whatsapp_url(s_txt), use_container_width=True)
            b2.link_button("𝕏 X", sx, use_container_width=True)
            b3.link_button("📘 Facebook", sfb, use_container_width=True)
            b4.link_button("✈️ Telegram", stg, use_container_width=True)
elif current_tab == "🏆 Table":
    th1, th2 = st.columns([2.6, 1.3])
    th1.subheader(f"🏆 {active_league if active_league != 'GLOBAL' else 'Main Pro'} Standings")
    if th2.button("📺 Venue TV Mode", use_container_width=True):
        st.query_params["view"], st.query_params["league"] = "tv", active_league
        st.rerun()

    cur_yr = datetime.now(ZoneInfo("Europe/London")).year
    tf_opts = [f"🏆 {cur_yr} Season", "📅 Last 7 Days", "🌐 All-Time"]
    t_frame = st.segmented_control("Timeframe:", tf_opts, default=tf_opts[0], key="lb_tf") or tf_opts[0]

    lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex, lb_hof = unpack_league_branding(all_leagues.get(active_league, {}).get("prize_note", ""))
    if active_league != "GLOBAL" and (lb_logo or lb_prize or lb_spon or lb_slogo or lb_ex or lb_hof):
        render_league_branding(active_league, lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex, lb_hof)

    render_ringside_corner(active_league, all_leagues, current_user=active_user)
    if active_league != "GLOBAL":
        tb_inv = all_leagues.get(active_league, {}).get("invite_code", "")
        if tb_inv:
            with st.expander("📲 Invite Players, Roster & A4 QR Poster", expanded=False):
                roster = get_league_roster(active_league, all_leagues, all_picks)
                picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").strip().upper() == active_league}
                st.markdown("**👥 Roster:** " + " • ".join([f"{m} {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
                render_unpicked_reminder_box(active_league, tb_inv, [m for m in roster if m.lower() not in picked_u])
                render_local_invite_kit(active_league, tb_inv, key_suffix="table_drawer", prize_note=lb_prize, logo_b64=lb_logo, spon_txt=lb_spon, slogo_b64=lb_slogo, extra_sponsors=lb_ex)

    crowd_pct = {fid: {w: sum(1 for x in [p for p in all_picks if p["fight_id"] == fid] if x["pick_winner"] == w) / max(1, len([p for p in all_picks if p["fight_id"] == fid])) for w in {x["pick_winner"] for x in [p for p in all_picks if p["fight_id"] == fid]}} for fid in fight_lookup}
    board = {m: {"Player": m, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": False} for m in (get_league_roster(active_league, all_leagues, all_picks) if active_league != "GLOBAL" else [])}
    breakdown_rows = []

    for p in all_picks:
        p_lg = (p.get("league_code") or "GLOBAL").upper()
        f_obj = fight_lookup.get(p["fight_id"], {})
        if p_lg != active_league and not (active_league == "GLOBAL" and (f_obj.get("league_scope") or "GLOBAL").upper() == "GLOBAL"):
            continue
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_streak": 0, "_best": 0, "_upsets": 0, "_has": True})["_has"] = True
        if f_obj and (f_obj.get("status") or "").upper() == "FINISHED":
            lk_dt = datetime.fromisoformat(str(f_obj.get("lock_time") or "").replace(" ", "T").replace("Z", "+00:00"))
            if t_frame.startswith("🏆") and lk_dt.astimezone(ZoneInfo("Europe/London")).year != cur_yr:
                continue
            if t_frame.startswith("📅") and lk_dt < (datetime.now(timezone.utc) - timedelta(days=7)):
                continue
            pts, ex = calculate_fight_points(p, f_obj)
            board[ek]["Total Points"] += pts
            board[ek]["Exact Calls"] += 1 if ex else 0
            board[ek]["Winners"] += 1 if pts > 0 else 0
            breakdown_rows.append({"Player": ek, "Bout": f"{f_obj['fighter_a']} vs {f_obj['fighter_b']}", "Pick": p["pick_winner"], "Result": f_obj.get("actual_winner"), "Pts": pts})
            if pts > 0:
                board[ek]["_streak"] += 1
                board[ek]["_best"] = max(board[ek]["_best"], board[ek]["_streak"])
                if crowd_pct.get(f_obj["id"], {}).get(p["pick_winner"], 1.0) < 0.25:
                    board[ek]["_upsets"] += 1
            else:
                board[ek]["_streak"] = 0

    if board:
        rows_out = [{"Player": v["Player"], "Badges": " • ".join((["⏳ Pending"] if not v["_has"] else []) + ([f"🔥 {v['_best']}x Streak"] if v["_best"] >= 3 else []) + (["🎯 Sniper"] if v["Exact Calls"] >= 2 else []) + (["💎 Underdog Hunter"] if v["_upsets"] >= 1 else [])) or "✅ Picks In", "Winners": v["Winners"], "Exact Calls": v["Exact Calls"], "Total Points": v["Total Points"]} for v in board.values()]
        df_lb = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
        scores_t = [tuple(df_lb.loc[i, ["Total Points", "Exact Calls", "Winners"]]) for i in range(len(df_lb))]
        ranks = [("👑 Joint #1" if scores_t.count(sc) > 1 else "👑 #1 Winner") if (scores_t.index(sc) == 0 and sc[0] > 0) else (f"T-#{scores_t.index(sc)+1}" if scores_t.count(sc) > 1 else f"#{scores_t.index(sc)+1}") for sc in scores_t]
        for idx, r in df_lb.iterrows():
            you_tag = " ⭐ YOU" if (active_user and r["Player"].lower() == active_user.lower()) else ""
            bd_col = "#d4af37" if idx == 0 and r["Total Points"] > 0 else "#1e2536"
            st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;background:#0a0d13;border:1px solid {bd_col};border-radius:10px;padding:8px 11px;margin-bottom:6px;'><div style='min-width:0;'><div style='font-size:13.5px;font-weight:800;color:#fff;'>{ranks[idx]} {r['Player']}{you_tag}</div><div style='font-size:11px;color:#94a3b8;margin-top:2px;'>🎯 {r['Exact Calls']} Exact • ✅ {r['Winners']} Wins • {r['Badges']}</div></div><div style='flex-shrink:0;font-size:16px;font-weight:900;color:#e5c158;'>{r['Total Points']} PTS</div></div>", unsafe_allow_html=True)
        pod_bytes = generate_podium_recap_png_bytes(active_league, t_frame, df_lb, len(df_lb), lb_logo, lb_spon, lb_slogo, lb_ex)
        st.download_button("🏆 Download Sunday Winner Podium (.png)", pod_bytes, f"{active_league.lower()}-podium.png", "image/png", use_container_width=True)
        if breakdown_rows:
            with st.expander("📊 Points Breakdown by Finished Bout", expanded=False):
                st.dataframe(pd.DataFrame(breakdown_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No points scored yet — standings update automatically as fights finish!")
elif current_tab == "🏟️ Host":
    st.subheader("🏟️ Private Club, Pub & Mates Leagues")
    if is_logged_in and active_league != "GLOBAL" and all_leagues.get(active_league, {}).get("creator_username", "").lower() == active_user.lower():
        render_host_league_manager(active_league, active_user, all_fights, all_leagues, all_picks)
        st.divider()

    render_concierge_setup_box(all_leagues, key_prefix="host_top", show_banner=True)

    h_mode = st.segmented_control("Action:", ["🏠 Join League", "➕ Create Free League", "🔐 Admin"], default="🏠 Join League") or "🏠 Join League"
    if h_mode.startswith("🏠"):
        with st.form("join_lg_tab"):
            j_lg = st.text_input("League Name", value=qp_league if qp_league != "GLOBAL" else "", placeholder="e.g. WITHAMABC").strip().upper()
            j_cd = st.text_input("Invite Code", value=qp_code, placeholder="e.g. BOX-123456").strip().upper()
            if st.form_submit_button("Enter League", type="primary", use_container_width=True):
                lo = all_leagues.get(j_lg)
                if not lo or j_cd != lo.get("invite_code", "").upper():
                    st.error("🔒 Invalid League Name or Invite Code.")
                else:
                    if is_logged_in:
                        record_league_member(j_lg, active_user, all_leagues)
                    st.session_state["active_league"], st.session_state["active_invite"], st.session_state["next_tab"] = j_lg, j_cd, "🥊 Card"
                    st.rerun()
    elif h_mode.startswith("➕"):
        c_logo = st.file_uploader("🖼️ Club / Pub Logo (Optional)", type=["png", "jpg", "jpeg", "webp"])
        c_slogo = st.file_uploader("🤝 Local Sponsor Logo (Optional)", type=["png", "jpg", "jpeg", "webp"])
        with st.form("create_lg_tab"):
            nl_name = st.text_input("New League Name", placeholder="e.g. REDLIONPUB").strip().upper()
            nl_host = st.text_input("Your Host Nickname", value=active_user, placeholder="e.g. CoachDave").strip()
            nl_pin = st.text_input("Host PIN (4+ chars)", type="password", value=st.session_state.get("active_pw", "")).strip()
            nl_prize = st.text_input("Offline Prize Note (Optional)", placeholder="e.g. £20 Bar Tab • Handled offline").strip()
            nl_spon = st.text_input("Local Sponsor Shoutout (Optional)", placeholder="e.g. Sponsored by Smith & Co Scaffolding").strip()
            if st.form_submit_button("🚀 Launch League & QR Poster", type="primary", use_container_width=True):
                if not is_clean_name(nl_name) or "GLOBAL" in nl_name or nl_name in all_leagues:
                    st.error("⚠️ Choose an available 3–20 character League Name.")
                elif not is_clean_name(nl_host) or len(nl_pin) < 4:
                    st.error("⚠️ Enter a valid Host Nickname and 4+ char PIN.")
                elif supabase:
                    nc = generate_invite_code()
                    packed_pw = pack_pin_and_recovery(nl_pin)
                    brand = pack_league_branding(nl_prize[:80], encode_logo_to_b64(c_logo), nl_spon[:90], encode_logo_to_b64(c_slogo))
                    supabase.table("leagues").insert({"league_name": nl_name, "invite_code": nc, "creator_username": nl_host, "selected_fights": "", "prize_note": brand, "members": f"AUTH:{nl_host}:{packed_pw}"}).execute()
                    clear_db_cache()
                    send_admin_alert_email(f"🏠 New League: {nl_name}", f"Host: {nl_host} | Code: {nc}")
                    st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"], st.session_state["next_tab"] = nl_host, nl_pin, nl_name, nc, True, "🏟️ Host"
                    st.rerun()
    else:
        apw = st.text_input("Admin Password", type="password")
        if apw == ADMIN_PASSWORD and supabase:
            render_full_admin_panel(all_fights, all_leagues, all_picks)

render_footer()
components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
