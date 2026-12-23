import os
import re
import io
import base64
import random
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from styles import inject_mobile_css
from scoring import (
    ROUND_GROUP_MAP, ROUND_GROUP_PILLS, round_num_to_group_code, format_round_group_label,
    is_double_points_fight, clean_title_text, format_uk_dual_odds, is_locked,
    format_fight_times, get_tiered_date_bucket, get_countdown_badge,
    calculate_fight_points, compute_player_summary, render_crowd_bar,
)
from media import (
    get_default_brand_logo_b64, encode_logo_to_b64, pack_league_branding,
    unpack_league_branding, get_all_sponsors, generate_qr_png_bytes,
    generate_a4_poster_pdf_bytes, build_whatsapp_url,
)
from auth_db import (
    supabase, load_data, clear_db_cache, send_admin_alert_email,
    pack_pin_and_recovery, check_pw, generate_invite_code,
    is_clean_name, find_existing_nickname,
    record_league_member, get_user_local_leagues, get_league_roster,
)

st.set_page_config(page_title="Final Bell • Boxing Fight Night Predictor", page_icon="🥊", layout="wide")
inject_mobile_css()

DEFAULT_APP_URL = "https://streamlit.app"
ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD", os.environ.get("ADMIN_PASSWORD", "Promoter2026"))
APP_SHARE_URL = st.secrets.get("APP_SHARE_URL", os.environ.get("APP_SHARE_URL", DEFAULT_APP_URL)).strip().rstrip("/") or DEFAULT_APP_URL
AFFILIATE_URL = st.secrets.get("AFFILIATE_URL", os.environ.get("AFFILIATE_URL", ""))
AFFILIATE_TEXT = st.secrets.get("AFFILIATE_TEXT", "🔥 Fight Night Free Bets & Boosted Odds (18+ T&Cs Apply)")

all_fights, all_leagues, all_picks = load_data()
fight_lookup = {f["id"]: f for f in all_fights}
qp = st.query_params
qp_league = qp.get("league", "").strip().upper()
qp_code = qp.get("code", "").strip().upper()
qp_view = qp.get("view", "").strip().lower()


def build_invite_link(league_code, invite_code):
    q = urllib.parse.urlencode({"league": league_code, "code": invite_code})
    return f"{APP_SHARE_URL}/?{q}"


def build_tv_link(league_code):
    q = urllib.parse.urlencode({"view": "tv", "league": league_code})
    return f"{APP_SHARE_URL}/?{q}"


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
        st.markdown(
            f"<div class='sponsor-card'>{img_h}<div><div style='font-size:10px; color:#e5c158; font-weight:800;'>🤝 OFFICIAL LOCAL SPONSOR</div>"
            f"<div style='font-size:13px; color:#fff; font-weight:600;'>{slot.get('text') or league_name}</div></div></div>",
            unsafe_allow_html=True,
        )


def render_invite_kit(league_code, invite_code, key_suffix="kit", prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sp=None):
    inv_url = build_invite_link(league_code, invite_code)
    tv_url = build_tv_link(league_code)
    msg = f"🥊 Join my Boxing Fight Night Predictor: {league_code}!\n100% Free — tap to enter:\n{inv_url}\n(Code: {invite_code})"
    c1, c2 = st.columns([1.2, 2.2])
    c1.image(generate_qr_png_bytes(inv_url, logo_b64), width=175)
    c1.download_button("📥 QR Card (.png)", generate_qr_png_bytes(inv_url, logo_b64), f"{league_code.lower()}-qr.png", "image/png", key=f"qr_{key_suffix}", use_container_width=True)
    c1.download_button("🖨️ A4 Poster (.pdf)", generate_a4_poster_pdf_bytes(league_code, invite_code, inv_url, prize_note, logo_b64, spon_txt, slogo_b64, extra_sp), f"{league_code.lower()}-poster.pdf", "application/pdf", key=f"pdf_{key_suffix}", use_container_width=True)
    c2.markdown("**Direct Invite Link:**")
    c2.code(inv_url, language="text")
    c2.markdown("**📺 Pub/Club Big-Screen TV Link:**")
    c2.code(tv_url, language="text")
    c2.link_button("📲 Share Invite on WhatsApp", build_whatsapp_url(msg), use_container_width=True)
if qp_view == "tv":
    tv_lg = qp_league if (qp_league and qp_league in all_leagues) else "GLOBAL"
    tv_info = all_leagues.get(tv_lg, {})
    tv_prize, tv_logo, tv_spon, tv_slogo, tv_ex, tv_hof = unpack_league_branding(tv_info.get("prize_note", ""))
    tv_code = tv_info.get("invite_code", "") if tv_lg != "GLOBAL" else ""
    tv_join = build_invite_link(tv_lg, tv_code) if (tv_lg != "GLOBAL" and tv_code) else APP_SHARE_URL

    t1, t2 = st.columns([4, 1])
    t1.markdown(f"<h2 style='margin:0; font-family:Cinzel,serif; color:#e5c158;'>📺 LIVE LEADERBOARD — {tv_lg if tv_lg != 'GLOBAL' else 'MAIN PRO CARD'}</h2>", unsafe_allow_html=True)
    if t2.button("✖ Exit TV", use_container_width=True):
        st.query_params.clear()
        st.rerun()

    @st.fragment(run_every=10)
    def tv_live_fragment():
        clear_db_cache()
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

        col_l, col_r = st.columns([2.4, 1])
        with col_l:
            if board:
                df_tv = pd.DataFrame(list(board.values())).sort_values(by=["Points", "Exact", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
                for idx, r in df_tv.head(12).iterrows():
                    bg = "#36290d" if idx == 0 else ("#161d2e" if idx == 1 else "#0d1017")
                    bd = "#d4af37" if idx == 0 else "#262d40"
                    st.markdown(
                        f"<div style='display:flex; justify-content:space-between; align-items:center; background:{bg}; border:2px solid {bd}; border-radius:12px; padding:10px 16px; margin-bottom:7px;'>"
                        f"<div style='font-size:21px; font-weight:800; color:#fff;'><span style='color:#e5c158; margin-right:10px;'>#{idx+1}</span>{r['Player']}</div>"
                        f"<div style='font-size:24px; font-weight:900; color:#e5c158;'>{r['Points']} PTS</div></div>",
                        unsafe_allow_html=True,
                    )
            else:
                st.info("Scan the QR code to lock in the first picks!")
        with col_r:
            st.image(generate_qr_png_bytes(tv_join, tv_logo), caption="SCAN TO PLAY FREE", use_container_width=True)
            if tv_prize:
                st.info(f"🏆 **Prize:** {tv_prize}")

    tv_live_fragment()
    st.stop()


@st.dialog("🔒 Lock In Your Picks")
def quick_auth_and_save_modal(pending_rows, target_lg, target_inv):
    st.caption(f"Locking in **{len(pending_rows)}** pick(s) for **{target_lg}** • 100% Free")
    with st.form("quick_lock_modal_form"):
        u_in = st.text_input("Your Nickname (3–20 chars)", placeholder="e.g. RingKing99").strip()
        p_in = st.text_input("4+ Character PIN / Password", type="password", placeholder="Remember this to edit picks").strip()
        r_in = st.text_input("Recovery Word (Optional)", placeholder="e.g. favourite fighter").strip()
        if st.form_submit_button("✅ Confirm & Lock In", type="primary", use_container_width=True):
            canon_u, saved_pins = find_existing_nickname(u_in, all_picks, all_leagues)
            if not is_clean_name(u_in):
                st.error("⚠️ Use 3–20 letters, numbers, spaces, or underscores.")
            elif len(p_in) < 4:
                st.error("⚠️ PIN must be at least 4 characters.")
            elif canon_u and not check_pw(p_in, saved_pins):
                st.error(f"🔒 **{canon_u}** is already registered — enter its PIN or choose another nickname.")
            else:
                final_u = canon_u or u_in
                packed_pw = pack_pin_and_recovery(p_in, r_in)
                for row in pending_rows:
                    row["username"] = final_u
                    row["pin"] = packed_pw
                if supabase:
                    supabase.table("picks").upsert(pending_rows, on_conflict="username,fight_id,league_code").execute()
                    record_league_member(target_lg, final_u, all_leagues, packed_pw)
                    clear_db_cache()
                st.session_state["active_user"] = final_u
                st.session_state["active_pw"] = p_in
                st.session_state["active_league"] = target_lg
                st.session_state["active_invite"] = target_inv
                st.session_state["profile_confirmed"] = True
                st.session_state["nav_tab"] = "📋 Slip"
                st.rerun()


invited_lg = all_leagues.get(qp_league) if (qp_league and qp_league != "GLOBAL" and qp_league in all_leagues and qp_code == all_leagues[qp_league].get("invite_code", "").upper()) else None
if invited_lg and not st.session_state.get("active_league"):
    st.session_state["active_league"] = qp_league
    st.session_state["active_invite"] = qp_code

is_logged_in = bool(st.session_state.get("profile_confirmed") and st.session_state.get("active_user"))
active_user = st.session_state.get("active_user", "")
active_league = st.session_state.get("active_league", "GLOBAL")

logo_b64 = get_default_brand_logo_b64()
st.markdown(
    f"<div class='hero-banner'><img src='data:image/png;base64,{logo_b64}' class='hero-logo'/>"
    f"<div class='hero-text'><h1>FINAL BELL <span>PREDICTOR</span></h1>"
    f"<p>Win <strong>+5</strong> • Method <strong>+3</strong> • Round Band <strong>+5</strong> • <strong>🔥 2X Main Events</strong></p></div></div>",
    unsafe_allow_html=True,
)

TABS = ["🥊 Card", "📋 Slip", "🏆 Table", "🏟️ Host"]
if "nav_tab" not in st.session_state or st.session_state["nav_tab"] not in TABS:
    st.session_state["nav_tab"] = "🥊 Card"
current_tab = st.radio("Nav", TABS, key="nav_tab", horizontal=True, label_visibility="collapsed")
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
                st.session_state["active_league"] = new_lg
                st.session_state["active_invite"] = all_leagues.get(new_lg, {}).get("invite_code", "")
                st.rerun()

    lg_info = all_leagues.get(active_league, {})
    inv_code = lg_info.get("invite_code", "") if active_league != "GLOBAL" else ""
    lg_prize, lg_logo, lg_spon, lg_slogo, lg_ex, lg_hof = unpack_league_branding(lg_info.get("prize_note", ""))

    c_top1, c_top2 = st.columns([3, 1.1])
    if active_league == "GLOBAL":
        c_top1.caption(f"🌍 **Main Pro Card** • {'Player: **' + active_user + '**' if is_logged_in else 'Tap winners below (No login needed to browse)'}")
    else:
        c_top1.caption(f"🏠 **League: {active_league}** • {'Player: **' + active_user + '**' if is_logged_in else 'Invited Guest — Tap picks below!'}")
    if is_logged_in:
        if c_top2.button("🚪 Log Out", use_container_width=True, key="top_logout"):
            st.session_state["profile_confirmed"] = False
            st.rerun()
    else:
        if c_top2.button("🔓 Log In", use_container_width=True, key="top_login"):
            st.session_state["nav_tab"] = "📋 Slip"
            st.rerun()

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
        d_groups = {}
        for item in avail_fights:
            bk, bl, _ = get_tiered_date_bucket(item.get("lock_time"))
            d_groups.setdefault(bk, {"label": bl, "fights": []})["fights"].append(item)
        s_dkeys = sorted(d_groups.keys(), key=lambda k: (0 if k.startswith("Y-") else (1 if k.startswith("M-") else 2), k))
        today_dk = f"D-{datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')}"
        def_dk = next((k for k in s_dkeys if k.startswith("D-") and k >= today_dk), s_dkeys[-1])
        d_opts = [f"{d_groups[k]['label']} ({len(d_groups[k]['fights'])})" for k in s_dkeys]
        d_map = {f"{d_groups[k]['label']} ({len(d_groups[k]['fights'])})": k for k in s_dkeys}
        chosen_d = st.pills("Date:", d_opts, default=next((o for o in d_opts if d_map[o] == def_dk), d_opts[0]), key=f"dp_{active_league}", label_visibility="collapsed") or d_opts[0]
        vis_fights = d_groups[d_map[chosen_d]]["fights"]
        open_vis = [vf for vf in vis_fights if vf["status"] == "OPEN" and not is_locked(vf["lock_time"])]

        with st.expander("⚙️ Card & League Tools (Randomise, Invite QR, Roster)", expanded=False):
            tc1, tc2 = st.columns(2)
            if tc1.button("🎲 Randomise Open", use_container_width=True, disabled=not open_vis):
                for vf in open_vis:
                    st.session_state[f"w_{active_league}_{vf['id']}"] = random.choice([f"🟥 {vf['fighter_a']}", f"🟦 {vf['fighter_b']}"])
                    st.session_state[f"m_{active_league}_{vf['id']}"] = random.choice(["💥 KO/TKO (+3)", "📋 Decision (+3)"])
                    st.session_state[f"r_{active_league}_{vf['id']}"] = random.choice(ROUND_GROUP_PILLS)
                st.rerun()
            if tc2.button("🧹 Clear Unsaved", use_container_width=True, disabled=not open_vis):
                for vf in open_vis:
                    if vf["id"] not in user_picks:
                        st.session_state[f"w_{active_league}_{vf['id']}"] = None
                st.rerun()
            if active_league != "GLOBAL" and inv_code:
                render_invite_kit(active_league, inv_code, key_suffix="card_drawer", prize_note=lg_prize, logo_b64=lg_logo, spon_txt=lg_spon, slogo_b64=lg_slogo, extra_sp=lg_ex)

        rows_to_save = []
        for f in vis_fights:
            locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
            ex_pick = user_picks.get(f["id"], {})
            with st.container(border=True):
                b1, b2 = st.columns([3, 1.3])
                b1.caption(f"🏟️ {f['event_name']} • **{format_fight_times(f['lock_time'])}**")
                b2.markdown(f"<div style='text-align:right;'>{get_countdown_badge(f['lock_time'], f['status'])}</div>", unsafe_allow_html=True)

                rec_a = f"({f['record_a']}) • " if f.get("record_a") else ""
                rec_b = f" • ({f['record_b']})" if f.get("record_b") else ""
                st.markdown(
                    f"<div class='bout-split'><div class='corner-red'><div class='corner-tag-r'>🟥 Red Corner</div>"
                    f"<div class='fighter-name'>{f['fighter_a']}</div><div class='fighter-meta'>{rec_a}{format_uk_dual_odds(f.get('odds_a'))}</div></div>"
                    f"<div class='vs-badge'>VS</div><div class='corner-blue'><div class='corner-tag-b'>Blue Corner 🟦</div>"
                    f"<div class='fighter-name'>{f['fighter_b']}</div><div class='fighter-meta'>{format_uk_dual_odds(f.get('odds_b'))}{rec_b}</div></div></div>",
                    unsafe_allow_html=True,
                )

                w_cls = re.sub(r"\b(?:4|6|8|10|12)\s*(?:rounds?|rds?|x3|x2)\s*•?\s*", "", f.get("weight_class") or "", flags=re.IGNORECASE).strip()
                t_inf = clean_title_text(f.get("title_info"))
                is_2x = is_double_points_fight(f)
                if w_cls or t_inf or is_2x:
                    badges = (
                        ("<span class='badge-pill' style='background:#7f1d1d; color:#fde68a; border:1px solid #d4af37; margin-right:5px;'>🔥 2X MAIN EVENT</span>" if is_2x else "")
                        + (f"<span class='badge-pill' style='background:#121621; color:#e2e8f0; border:1px solid #262d40; margin-right:5px;'>⚖️ {w_cls}</span>" if w_cls else "")
                        + (f"<span class='badge-pill' style='background:#291f0d; color:#f3d98b; border:1px solid #d4af37;'>🏆 {t_inf}</span>" if t_inf else "")
                    )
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
                                def_r = f"{'⚡' if egc == 2 else ('🔥' if egc == 6 else '🏁')} {ROUND_GROUP_MAP[egc]}" if egc in ROUND_GROUP_MAP else ROUND_GROUP_PILLS[1]
                                sel_r = st.segmented_control("3️⃣ Stoppage Round (+5 pts):", ROUND_GROUP_PILLS, default=def_r, key=f"r_{active_league}_{f['id']}") or def_r
                                pr = 2 if sel_r.startswith("⚡") else (6 if sel_r.startswith("🔥") else 10)
                            else:
                                pr = None
                        rows_to_save.append({
                            "username": active_user,
                            "pin": pack_pin_and_recovery(st.session_state.get("active_pw", "")) if is_logged_in else "",
                            "league_code": active_league,
                            "league_pin": inv_code,
                            "fight_id": f["id"],
                            "pick_winner": pw,
                            "pick_method": pm,
                            "pick_round": pr,
                        })

        if open_vis:
            btn_lbl = f"🔒 Lock In {len(rows_to_save)} Pick(s)" if is_logged_in else f"🔒 Lock In {len(rows_to_save)} Pick(s) (Set PIN)"
            if st.button(btn_lbl, type="primary", use_container_width=True, disabled=(len(rows_to_save) == 0)):
                if is_logged_in and supabase:
                    supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id,league_code").execute()
                    record_league_member(active_league, active_user, all_leagues, rows_to_save[0]["pin"])
                    clear_db_cache()
                    st.session_state["nav_tab"] = "📋 Slip"
                    st.rerun()
                else:
                    quick_auth_and_save_modal(rows_to_save, active_league, inv_code)

    if AFFILIATE_URL:
        st.markdown(f"<div style='text-align:center; margin-top:10px;'><a href='{AFFILIATE_URL}' target='_blank' style='color:#e5c158; font-weight:700;'>{AFFILIATE_TEXT} 👉</a></div>", unsafe_allow_html=True)

elif current_tab == "📋 Slip":
    if not is_logged_in:
        st.subheader("🔓 Log In or Create Free Account")
        with st.form("slip_login_form"):
            c1, c2 = st.columns(2)
            lu = c1.text_input("Nickname", placeholder="e.g. RingKing99").strip()
            lp = c2.text_input("PIN / Password", type="password").strip()
            if st.form_submit_button("Enter My Slip", type="primary", use_container_width=True):
                canon_u, saved_pins = find_existing_nickname(lu, all_picks, all_leagues)
                if not is_clean_name(lu) or len(lp) < 4:
                    st.error("⚠️ Enter a valid nickname (3+ chars) and PIN (4+ chars).")
                elif canon_u and not check_pw(lp, saved_pins):
                    st.error(f"🔒 Incorrect PIN for **{canon_u}**.")
                else:
                    final_u = canon_u or lu
                    record_league_member(active_league, final_u, all_leagues, pack_pin_and_recovery(lp))
                    st.session_state["active_user"] = final_u
                    st.session_state["active_pw"] = lp
                    st.session_state["profile_confirmed"] = True
                    st.rerun()
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == active_league]
        p_sum = compute_player_summary(my_rows, fight_lookup)
        m1, m2, m3 = st.columns(3)
        m1.metric("🏆 Points", p_sum["pts"])
        m2.metric("🎯 Exact", p_sum["exact"])
        m3.metric("📈 Win %", f"{p_sum['acc']}%" if p_sum["scored"] else "—")

        if not my_rows:
            st.info("No picks locked in for this card yet — tap **🥊 Card** to make your picks!")
        else:
            slip_lines = [f"🥊 {active_user}'s Picks ({active_league}):"]
            for p in my_rows:
                f = fight_lookup.get(p["fight_id"])
                if not f:
                    continue
                r_txt = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                slip_lines.append(f"• {f['fighter_a']} vs {f['fighter_b']}: {p['pick_winner']} ({p.get('pick_method', '')}){r_txt}")
                with st.container(border=True):
                    sc1, sc2 = st.columns([3, 1.2])
                    sc1.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}**\n\nPick: **{p['pick_winner']}** ({p.get('pick_method', '')}){r_txt}")
                    if f["status"] == "FINISHED":
                        sc2.success(f"+{calculate_fight_points(p, f)[0]} pts")
                    elif is_locked(f["lock_time"]):
                        sc2.warning("🔒 Locked")
                    else:
                        sc2.info("⏳ Open")
            inv_c = all_leagues.get(active_league, {}).get("invite_code", "")
            join_u = build_invite_link(active_league, inv_c) if (active_league != "GLOBAL" and inv_c) else APP_SHARE_URL
            st.link_button("📲 Share My Picks on WhatsApp", build_whatsapp_url("\n".join(slip_lines + [f"\nBeat my picks free 👉 {join_u}"])), use_container_width=True)
elif current_tab == "🏆 Table":
    th1, th2 = st.columns([2.6, 1.3])
    th1.subheader(f"🏆 {active_league if active_league != 'GLOBAL' else 'Main Pro'} Standings")
    if th2.button("📺 Venue TV Mode", use_container_width=True):
        st.query_params["view"] = "tv"
        st.query_params["league"] = active_league
        st.rerun()

    board = {m: {"Player": m, "Winners": 0, "Exact": 0, "Points": 0} for m in (get_league_roster(active_league, all_leagues, all_picks) if active_league != "GLOBAL" else [])}
    for p in all_picks:
        p_lg = (p.get("league_code") or "GLOBAL").upper()
        f_obj = fight_lookup.get(p["fight_id"], {})
        if p_lg != active_league and not (active_league == "GLOBAL" and (f_obj.get("league_scope") or "GLOBAL").upper() == "GLOBAL"):
            continue
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact": 0, "Points": 0})
        if f_obj and (f_obj.get("status") or "").upper() == "FINISHED":
            pts, ex = calculate_fight_points(p, f_obj)
            board[ek]["Points"] += pts
            board[ek]["Exact"] += 1 if ex else 0
            board[ek]["Winners"] += 1 if pts > 0 else 0

    if board:
        df_lb = pd.DataFrame(list(board.values())).sort_values(by=["Points", "Exact", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
        for idx, r in df_lb.iterrows():
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                c1.markdown(f"**#{idx+1} {r['Player']}**\n\n🎯 {r['Exact']} Exact • ✅ {r['Winners']} Winners")
                c2.markdown(f"<div style='text-align:right; font-size:20px; font-weight:900; color:#e5c158;'>{r['Points']} PTS</div>", unsafe_allow_html=True)
    else:
        st.info("No points scored yet — standings update automatically as fights finish!")

elif current_tab == "🏟️ Host":
    st.subheader("🏟️ Private Club, Pub & Mates Leagues")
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
                    st.session_state["active_league"] = j_lg
                    st.session_state["active_invite"] = j_cd
                    st.session_state["nav_tab"] = "🥊 Card"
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
                if not is_clean_name(nl_name) or nl_name == "GLOBAL" or nl_name in all_leagues:
                    st.error("⚠️ Choose an available 3–20 character League Name.")
                elif not is_clean_name(nl_host) or len(nl_pin) < 4:
                    st.error("⚠️ Enter a valid Host Nickname and 4+ char PIN.")
                elif supabase:
                    nc = generate_invite_code()
                    packed_pw = pack_pin_and_recovery(nl_pin)
                    brand = pack_league_branding(nl_prize[:80], encode_logo_to_b64(c_logo), nl_spon[:90], encode_logo_to_b64(c_slogo))
                    supabase.table("leagues").insert({
                        "league_name": nl_name, "invite_code": nc, "creator_username": nl_host,
                        "selected_fights": "", "prize_note": brand, "members": f"AUTH:{nl_host}:{packed_pw}"
                    }).execute()
                    clear_db_cache()
                    send_admin_alert_email(f"🏠 New League: {nl_name}", f"Host: {nl_host} | Code: {nc}")
                    st.session_state["active_user"] = nl_host
                    st.session_state["active_pw"] = nl_pin
                    st.session_state["active_league"] = nl_name
                    st.session_state["active_invite"] = nc
                    st.session_state["profile_confirmed"] = True
                    st.session_state["nav_tab"] = "🥊 Card"
                    st.rerun()

    else:
        apw = st.text_input("Admin Password", type="password")
        if apw == ADMIN_PASSWORD and supabase:
            st.success(f"Connected • {len(all_fights)} Fights • {len(all_picks)} Picks")
            if st.button("🔄 Refresh Database Cache", use_container_width=True):
                clear_db_cache()
                st.rerun()
            open_f = [f for f in all_fights if f["status"] == "OPEN"]
            if open_f:
                sel_f = st.selectbox("Grade Open Fight:", open_f, format_func=lambda x: f"{x['fighter_a']} vs {x['fighter_b']}")
                gw = st.segmented_control("Winner:", [sel_f["fighter_a"], sel_f["fighter_b"], "Draw"], default=sel_f["fighter_a"])
                gm = st.segmented_control("Method:", ["KO/TKO", "Decision", "Draw"], default="KO/TKO")
                gr = st.pills("Round:", list(range(1, 13)), default=6) if gm == "KO/TKO" else None
                if st.button("✅ Save Official Result", type="primary", use_container_width=True):
                    supabase.table("fights").update({"status": "FINISHED", "actual_winner": gw, "actual_method": gm, "actual_round": gr}).eq("id", sel_f["id"]).execute()
                    clear_db_cache()
                    st.rerun()

components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
