import os
import base64
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Final Bell Predictor | Free UK Boxing Fight Night Picks", page_icon="🥊", layout="centered", initial_sidebar_state="collapsed")

from styles import inject_mobile_css
from auth_db import (
    supabase, load_data, clear_db_cache, send_admin_alert_email,
    pack_pin_and_recovery, check_pw, has_recovery_set, check_recovery_word,
    generate_invite_code, is_clean_name, find_existing_nickname,
    record_league_member, get_user_local_leagues, get_league_roster,
    update_user_credentials_everywhere, leave_local_league,
)
from scoring import (
    ROUND_GROUP_MAP, ROUND_GROUP_PILLS, round_num_to_group_code, format_round_group_label,
    is_double_points_fight, clean_title_text, is_locked, format_fight_times,
    get_tiered_date_bucket, get_countdown_badge, calculate_fight_points,
    compute_player_summary, render_crowd_bar,
    fetch_live_boxing_odds_and_sync, get_split_fighter_odds,
)
from media import (
    get_default_brand_logo_b64, encode_logo_to_b64, pack_league_branding,
    unpack_league_branding, get_all_sponsors, build_whatsapp_url,
)
from features import (
    build_invite_link, render_footer, generate_podium_recap_png_bytes,
    render_unpicked_reminder_box, render_ringside_corner, render_local_invite_kit,
    build_share_slip_text, show_confirmation_modal, render_concierge_setup_box,
    render_host_league_manager, render_full_admin_panel,
)
from tv_mode import render_tv_mode

ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD", os.environ.get("ADMIN_PASSWORD", "boxingadmin2026"))
inject_mobile_css()

all_fights, all_leagues, all_picks = load_data()
fight_lookup = {f["id"]: f for f in all_fights}
qp_view = str(st.query_params.get("view", "")).lower()
qp_league = str(st.query_params.get("league", "")).strip().upper()
qp_code = str(st.query_params.get("code", "")).strip().upper()
qp_host = str(st.query_params.get("host", "")).strip()
qp_key = str(st.query_params.get("key", "")).strip()

if qp_view == "tv":
    render_tv_mode(qp_league or "GLOBAL", all_fights, all_leagues, all_picks, fight_lookup)
    st.stop()
for k, v in [("active_user", ""), ("active_pw", ""), ("active_league", "GLOBAL"), ("active_invite", ""), ("profile_confirmed", False)]:
    st.session_state.setdefault(k, v)

if qp_league and qp_host and qp_key and qp_league in all_leagues:
    lg_m = all_leagues[qp_league]
    _, m_pins = find_existing_nickname(qp_host, all_picks, all_leagues)
    if lg_m.get("creator_username", "").lower() == qp_host.lower() and check_pw(qp_key, m_pins):
        st.session_state["active_user"], st.session_state["active_pw"], st.session_state["active_league"], st.session_state["active_invite"], st.session_state["profile_confirmed"] = qp_host, qp_key, qp_league, lg_m.get("invite_code", ""), True
        st.query_params.clear()
        st.rerun()
elif qp_league and qp_code and qp_league in all_leagues and all_leagues[qp_league].get("invite_code", "").upper() == qp_code:
    st.session_state["active_league"], st.session_state["active_invite"] = qp_league, qp_code
    st.query_params.clear()

active_user = st.session_state["active_user"]
is_logged_in = bool(active_user and st.session_state["profile_confirmed"])
active_league = st.session_state["active_league"] if st.session_state["active_league"] in all_leagues or st.session_state["active_league"] == "GLOBAL" else "GLOBAL"

st.markdown(f"<div class='hero-banner'><img class='hero-logo' src='data:image/png;base64,{get_default_brand_logo_b64()}'><div class='hero-text'><h1>FINAL BELL <span>PREDICTOR</span></h1><p>Free UK & World Boxing Picks • Live Odds • Club & Pub Leagues</p></div></div>", unsafe_allow_html=True)

if is_logged_in:
    u_lgs = ["GLOBAL"] + get_user_local_leagues(active_user, all_picks, all_leagues)
    if active_league not in u_lgs:
        u_lgs.append(active_league)
    c_u, c_lg = st.columns([1.3, 1.7])
    c_u.markdown(f"<div style='padding-top:6px;font-size:12.5px;color:#e5c158;font-weight:800;'>🥊 {active_user}</div>", unsafe_allow_html=True)
    if len(u_lgs) > 1:
        sel_lg = c_lg.selectbox("League:", u_lgs, index=u_lgs.index(active_league), format_func=lambda x: "🌐 Main Pro" if x == "GLOBAL" else f"🏟️ {x}", label_visibility="collapsed")
        if sel_lg != active_league:
            st.session_state["active_league"] = sel_lg
            st.rerun()
    else:
        c_lg.markdown(f"<div style='padding-top:6px;font-size:12px;color:#94a3b8;text-align:right;'>{'🌐 Main Pro' if active_league == 'GLOBAL' else f'🏟️ {active_league}'}</div>", unsafe_allow_html=True)

nav_opts = ["🚪 Out" if is_logged_in else "🔓 Log In", "🥊 Card", "📋 Slip", "🏆 Table", "🏟️ Host"]
if "next_tab" in st.session_state:
    st.session_state["main_nav"] = st.session_state.pop("next_tab")
current_tab = st.segmented_control("Nav", nav_opts, default=nav_opts[1], key="main_nav", label_visibility="collapsed") or nav_opts[1]
if current_tab.startswith(("🔓", "🚪")):
    if is_logged_in:
        st.success(f"Signed in as **{active_user}**")
        _, u_pins = find_existing_nickname(active_user, all_picks, all_leagues)
        if not has_recovery_set(u_pins):
            with st.expander("🔐 Set Secret Recovery Word (Recommended)", expanded=False):
                with st.form("set_rec_form"):
                    rw = st.text_input("Recovery Word (for forgotten PINs):").strip()
                    if st.form_submit_button("Save Recovery Word", use_container_width=True) and len(rw) >= 3 and st.session_state.get("active_pw"):
                        update_user_credentials_everywhere(active_user, pack_pin_and_recovery(st.session_state["active_pw"], rw), all_leagues)
                        st.success("✅ Recovery word saved!")
        if active_league != "GLOBAL" and all_leagues.get(active_league, {}).get("creator_username", "").lower() != active_user.lower():
            if st.button(f"🚪 Leave {active_league} League", use_container_width=True):
                leave_local_league(active_league, active_user, all_leagues)
                st.session_state.update({"active_league": "GLOBAL", "next_tab": "🥊 Card"})
                st.rerun()
        if st.button("🚪 Sign Out", type="primary", use_container_width=True):
            st.session_state.update({"active_user": "", "active_pw": "", "profile_confirmed": False, "active_league": "GLOBAL", "next_tab": "🥊 Card"})
            st.rerun()
    else:
        auth_mode = st.segmented_control("Mode:", ["🔑 Log In", "✨ Sign Up", "❓ Forgot PIN"], default="🔑 Log In") or "🔑 Log In"
        with st.form("auth_form"):
            in_user = st.text_input("Nickname", placeholder="e.g. TysonFan99").strip()
            in_pin = st.text_input("PIN (4+ chars)", type="password").strip() if not auth_mode.startswith("❓") else ""
            in_rec = st.text_input("Recovery Word (Optional)" if auth_mode.startswith("✨") else "Secret Recovery Word", placeholder="e.g. mother's maiden name").strip() if not auth_mode.startswith("🔑") else ""
            new_p = st.text_input("New PIN (4+ chars)", type="password").strip() if auth_mode.startswith("❓") else ""
            if st.form_submit_button("Continue", type="primary", use_container_width=True):
                ex_canon, ex_pins = find_existing_nickname(in_user, all_picks, all_leagues)
                if auth_mode.startswith("🔑"):
                    if ex_canon and check_pw(in_pin, ex_pins):
                        st.session_state.update({"active_user": ex_canon, "active_pw": in_pin, "profile_confirmed": True, "next_tab": "🥊 Card"})
                        st.rerun()
                    else:
                        st.error("❌ Incorrect Nickname or PIN.")
                elif auth_mode.startswith("✨"):
                    if not is_clean_name(in_user) or len(in_pin) < 4:
                        st.error("⚠️ Nickname must be 3–20 letters/numbers and PIN 4+ chars.")
                    elif ex_canon:
                        st.error("⚠️ Nickname already taken — switch to Log In.")
                    else:
                        packed = pack_pin_and_recovery(in_pin, in_rec)
                        if supabase:
                            if "GLOBAL" in all_leagues:
                                record_league_member("GLOBAL", in_user, all_leagues, packed)
                            else:
                                supabase.table("leagues").insert({
                                    "league_name": "GLOBAL", "invite_code": "PRO", "creator_username": "SYSTEM",
                                    "selected_fights": "", "prize_note": "", "members": f"AUTH:{in_user}:{packed}",
                                }).execute()
                                clear_db_cache()
                        st.session_state.update({"active_user": in_user, "active_pw": in_pin, "profile_confirmed": True, "next_tab": "🥊 Card"})
                        st.rerun()
                else:
                    if ex_canon and check_recovery_word(in_rec, ex_pins) and len(new_p) >= 4:
                        update_user_credentials_everywhere(ex_canon, pack_pin_and_recovery(new_p, in_rec), all_leagues)
                        st.session_state.update({"active_user": ex_canon, "active_pw": new_p, "profile_confirmed": True, "next_tab": "🥊 Card"})
                        st.rerun()
                    else:
                        st.error("❌ Recovery word did not match.")
elif current_tab == "🥊 Card":
    odds_map, _ = fetch_live_boxing_odds_and_sync(supabase)
    if active_league != "GLOBAL":
        lg_o = all_leagues.get(active_league, {})
        pz, lg_b, sp_t, sp_b, ex_s, hof = unpack_league_branding(lg_o.get("prize_note", ""))
        if lg_b or pz or sp_t:
            st.markdown(f"<div class='sponsor-card'>{f'<img src=\"data:image/png;base64,{lg_b}\" style=\"width:38px;height:38px;border-radius:8px;\">' if lg_b else ''}<div><div style='font-size:12.5px;font-weight:800;color:#e5c158;'>🏟️ {active_league} {f'• 🏆 {pz}' if pz else ''}</div>{f'<div style=\"font-size:11px;color:#cbd5e1;\">🤝 {sp_t}</div>' if sp_t else ''}</div></div>", unsafe_allow_html=True)
        if hof:
            st.markdown(f"<div class='hof-strip'>👑 <strong>Hall of Fame:</strong> {hof}</div>", unsafe_allow_html=True)
        render_ringside_corner(active_league, all_leagues, active_user)

    with st.expander("ℹ️ How Scoring Works (5 + 3 + 5 pts • 2X Main Events)", expanded=False):
        st.markdown("• **+5 PTS** Correct Fight Winner &nbsp;•&nbsp; **+3 PTS** Exact Method (`KO/TKO` or `Decision`) &nbsp;•&nbsp; **+5 PTS** Exact KO Round Group (`1–4`, `5–8`, `9–12`) &nbsp;•&nbsp; **🔥 2X Double Points** on Main Events!")

    sel_dates = [x.replace("DATE:", "", 1) for x in (all_leagues.get(active_league, {}).get("selected_fights") or "").split(",") if x.strip().startswith("DATE:")]
    card_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == active_league or (active_league != "GLOBAL" and (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and (not sel_dates or get_tiered_date_bucket(f.get("lock_time"))[0] in sel_dates))]
    open_card = sorted([f for f in card_fights if f.get("status") == "OPEN" and not is_locked(f.get("lock_time"))], key=lambda x: str(x.get("lock_time") or ""))

    if not open_card:
        st.info("⏳ No open bouts on this card right now — check **🏆 Table** or **📋 Slip**!")
    else:
        buckets = {}
        for f in open_card:
            bk, bl, _ = get_tiered_date_bucket(f.get("lock_time"))
            buckets.setdefault(bk, (bl, []))[1].append(f)
        b_keys = list(buckets.keys())
        chosen_bk = st.pills("Date:", b_keys, default=b_keys[0], format_func=lambda k: f"{buckets[k][0]} ({len(buckets[k][1])})", label_visibility="collapsed") or b_keys[0]
        day_fights = buckets[chosen_bk][1]
        my_picks_map = {p["fight_id"]: p for p in all_picks if is_logged_in and p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == active_league}

        with st.form("card_picks_form"):
            pending_upserts = []
            for f in day_fights:
                fid = f["id"]
                ex_p = my_picks_map.get(fid, {})
                is_2x = is_double_points_fight(f)
                badge_2x = "<span class='badge-pill' style='background:#7f1d1d;color:#fde68a;border:1px solid #d4af37;margin-left:5px;'>🔥 2X PTS</span>" if is_2x else ""
                wt_lbl = clean_title_text(f.get("weight_class"))
                ti_lbl = clean_title_text(f.get("title_info"))
                div_str = " • ".join([x for x in [wt_lbl, ti_lbl] if x])
                div_html = f"<div style='font-size:10.5px;color:#e5c158;font-weight:700;margin-top:2px;'>🏆 {div_str}</div>" if div_str else ""
                rec_a_html = f"<div style='font-size:10.5px;color:#94a3b8;'>({f['record_a']})</div>" if f.get("record_a") else ""
                rec_b_html = f"<div style='font-size:10.5px;color:#94a3b8;'>({f['record_b']})</div>" if f.get("record_b") else ""
                red_o, blue_o = get_split_fighter_odds(f["fighter_a"], f["fighter_b"], odds_map)
                st.markdown(
                    f"<div style='display:flex;justify-content:space-between;align-items:center;margin-top:8px;'>"
                    f"<div><span style='font-size:11px;color:#94a3b8;font-weight:700;'>{f.get('event_name') or 'Pro Fight Night'} • {format_fight_times(f.get('lock_time'))}</span>{div_html}</div>"
                    f"<div>{get_countdown_badge(f.get('lock_time'), f.get('status'))}{badge_2x}</div></div>"
                    f"<div class='bout-split'><div class='corner-red'><div class='corner-tag-r'>🟥 Red Corner</div><div class='fighter-name'>{f['fighter_a']}</div>{rec_a_html}{red_o}</div>"
                    f"<div class='vs-badge'>VS</div><div class='corner-blue'><div class='corner-tag-b'>Blue Corner 🟦</div><div class='fighter-name'>{f['fighter_b']}</div>{rec_b_html}{blue_o}</div></div>",
                    unsafe_allow_html=True,
                )
                render_crowd_bar(f, all_picks)
                w_opts = ["Skip", f["fighter_a"], f["fighter_b"], "Draw"]
                w_def = ex_p.get("pick_winner") if ex_p.get("pick_winner") in w_opts else "Skip"
                pw = st.segmented_control("Winner:", w_opts, default=w_def, key=f"w_{fid}", label_visibility="collapsed") or "Skip"
                c_m, c_r = st.columns(2)
                m_opts = ["KO/TKO", "Decision"]
                pm = c_m.segmented_control("Method:", m_opts, default=ex_p.get("pick_method") if ex_p.get("pick_method") in m_opts else "KO/TKO", key=f"m_{fid}", label_visibility="collapsed") or "KO/TKO"
                rg_codes = [2, 6, 10]
                pr = c_r.segmented_control("Round:", rg_codes, default=round_num_to_group_code(ex_p.get("pick_round")) or 6, format_func=lambda c: ROUND_GROUP_PILLS[rg_codes.index(c)], key=f"r_{fid}", label_visibility="collapsed") or 6
                if pw != "Skip":
                    pending_upserts.append({"username": active_user, "pin": pack_pin_and_recovery(st.session_state.get("active_pw", "")), "fight_id": fid, "league_code": active_league, "pick_winner": pw, "pick_method": "Draw" if pw == "Draw" else pm, "pick_round": pr if (pw != "Draw" and pm == "KO/TKO") else None})

            if st.form_submit_button("🔒 Lock In My Picks", type="primary", use_container_width=True):
                if not is_logged_in:
                    st.warning("🔓 Tap **Log In** on the top left first to save your picks!")
                elif not pending_upserts:
                    st.warning("Select at least one fighter before locking in.")
                elif supabase:
                    for row in pending_upserts:
                        supabase.table("picks").delete().eq("fight_id", row["fight_id"]).eq("league_code", active_league).ilike("username", active_user).execute()
                    supabase.table("picks").insert(pending_upserts).execute()
                    clear_db_cache()
                    show_confirmation_modal(active_user, active_league, pending_upserts, fight_lookup, all_leagues.get(active_league, {}).get("invite_code", ""))

    recent_fin = sorted([f for f in card_fights if f.get("status") == "FINISHED"], key=lambda x: str(x.get("lock_time") or ""), reverse=True)[:8]
    if recent_fin:
        with st.expander(f"✅ Recent Official Results ({len(recent_fin)})", expanded=False):
            for rf in recent_fin:
                rd_s = f" (Rd {rf['actual_round']})" if rf.get("actual_method") == "KO/TKO" and rf.get("actual_round") else ""
                st.markdown(f"<div style='background:#0a0d13;border:1px solid #1e2536;border-radius:8px;padding:6px 10px;margin-bottom:5px;display:flex;justify-content:space-between;font-size:11.5px;'><span style='color:#cbd5e1;'>{rf['fighter_a']} vs {rf['fighter_b']}</span><span style='color:#10b981;font-weight:800;'>🏆 {rf.get('actual_winner', '')} • {rf.get('actual_method', '')}{rd_s}</span></div>", unsafe_allow_html=True)

    render_concierge_setup_box(all_leagues, key_prefix="card_btm", show_banner=True)
elif current_tab == "📋 Slip":
    if not is_logged_in:
        st.info("🔓 Log in to view and share your fight slip.")
    else:
        u_rows = [p for p in all_picks if p["username"].lower() == active_user.lower() and (p.get("league_code") or "GLOBAL").upper() == active_league]
        summ = compute_player_summary(u_rows, fight_lookup)
        stk_html = f"<div style='text-align:center;font-size:11.5px;color:#f97316;font-weight:800;margin-bottom:6px;'>🔥 Current Winning Streak: {summ['streak']} in a row!</div>" if summ["streak"] >= 2 else ""
        st.markdown(f"<div style='display:grid;grid-template-columns:repeat(4,1fr);gap:6px;background:#0b0e14;border:1px solid #d4af37;border-radius:12px;padding:8px;text-align:center;margin-bottom:6px;'><div><div style='font-size:10px;color:#94a3b8;'>POINTS</div><div style='font-size:18px;font-weight:900;color:#e5c158;'>{summ['pts']}</div></div><div><div style='font-size:10px;color:#94a3b8;'>EXACT</div><div style='font-size:18px;font-weight:900;color:#10b981;'>{summ['exact']}</div></div><div><div style='font-size:10px;color:#94a3b8;'>WINNERS</div><div style='font-size:18px;font-weight:900;color:#fff;'>{summ['wins']}/{summ['scored']}</div></div><div><div style='font-size:10px;color:#94a3b8;'>ACCURACY</div><div style='font-size:18px;font-weight:900;color:#60a5fa;'>{summ['acc']}%</div></div></div>{stk_html}", unsafe_allow_html=True)
        if u_rows:
            slip_txt = build_share_slip_text(active_user, active_league, u_rows, fight_lookup, all_leagues.get(active_league, {}).get("invite_code", ""))
            st.link_button("📲 Share Slip on WhatsApp", build_whatsapp_url(slip_txt), type="primary", use_container_width=True)
            for p in u_rows:
                f = fight_lookup.get(p["fight_id"])
                if not f:
                    continue
                pts, ex = calculate_fight_points(p, f)
                st_tag = f"✅ +{pts} PTS {'🎯' if ex else ''}" if f.get("status") == "FINISHED" and pts > 0 else ("❌ 0 PTS" if f.get("status") == "FINISHED" else "⏳ Open")
                r_lbl = f" • {format_round_group_label(p['pick_round'])}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
                st.markdown(f"<div style='background:#0a0d13;border:1px solid #1e2536;border-radius:10px;padding:8px 10px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;'><div><div style='font-size:12.5px;font-weight:800;color:#fff;'>{f['fighter_a']} vs {f['fighter_b']}</div><div style='font-size:11px;color:#e5c158;'>Pick: {p['pick_winner']} ({p.get('pick_method', '')}{r_lbl})</div></div><div style='font-size:11.5px;font-weight:800;color:#cbd5e1;'>{st_tag}</div></div>", unsafe_allow_html=True)
        else:
            st.info("No picks locked in for this league yet.")

elif current_tab == "🏆 Table":
    th1, th2 = st.columns([2.6, 1.3])
    th1.subheader(f"🏆 {'Main Pro' if active_league == 'GLOBAL' else active_league} Standings")
    if th2.button("📺 Venue TV Mode", use_container_width=True):
        st.query_params["view"], st.query_params["league"] = "tv", active_league
        st.rerun()

    cur_yr = datetime.now(ZoneInfo("Europe/London")).year
    tf_opts = [f"🏆 {cur_yr} Season", "📅 Last 7 Days", "🌐 All-Time"]
    t_frame = st.segmented_control("Timeframe:", tf_opts, default=tf_opts[0], key="lb_tf") or tf_opts[0]
    lb_prize, lb_logo, lb_spon, lb_slogo, lb_ex, lb_hof = unpack_league_branding(all_leagues.get(active_league, {}).get("prize_note", ""))

    if active_league != "GLOBAL":
        tb_inv = all_leagues.get(active_league, {}).get("invite_code", "")
        if tb_inv:
            with st.expander("📲 Invite Players, Roster & A4 QR Poster", expanded=False):
                roster = get_league_roster(active_league, all_leagues, all_picks)
                picked_u = {p["username"].lower() for p in all_picks if (p.get("league_code") or "").strip().upper() == active_league}
                st.markdown("**👥 Roster:** " + " • ".join([f"{m} {'✅' if m.lower() in picked_u else '⏳'}" for m in roster]))
                render_unpicked_reminder_box(active_league, tb_inv, [m for m in roster if m.lower() not in picked_u])
                render_local_invite_kit(active_league, tb_inv, key_suffix="table_drawer", prize_note=lb_prize, logo_b64=lb_logo, spon_txt=lb_spon, slogo_b64=lb_slogo, extra_sponsors=lb_ex)

    board = {m: {"Player": m, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_has": False} for m in (get_league_roster(active_league, all_leagues, all_picks) if active_league != "GLOBAL" else [])}
    for p in all_picks:
        if (p.get("league_code") or "GLOBAL").upper() != active_league:
            continue
        f_obj = fight_lookup.get(p["fight_id"], {})
        ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
        board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact Calls": 0, "Total Points": 0, "_has": True})["_has"] = True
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

    if board:
        rows_out = [{"Player": v["Player"], "Winners": v["Winners"], "Exact Calls": v["Exact Calls"], "Total Points": v["Total Points"]} for v in board.values()]
        df_lb = pd.DataFrame(rows_out).sort_values(by=["Total Points", "Exact Calls", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
        for idx, r in df_lb.iterrows():
            you_tag = " ⭐ YOU" if (active_user and r["Player"].lower() == active_user.lower()) else ""
            bd_col = "#d4af37" if idx == 0 and r["Total Points"] > 0 else "#1e2536"
            st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center;background:#0a0d13;border:1px solid {bd_col};border-radius:10px;padding:8px 11px;margin-bottom:6px;'><div><div style='font-size:13.5px;font-weight:800;color:#fff;'>#{idx+1} {r['Player']}{you_tag}</div><div style='font-size:11px;color:#94a3b8;'>🎯 {r['Exact Calls']} Exact • ✅ {r['Winners']} Wins</div></div><div style='font-size:16px;font-weight:900;color:#e5c158;'>{r['Total Points']} PTS</div></div>", unsafe_allow_html=True)
        pod_bytes = generate_podium_recap_png_bytes(active_league, t_frame, df_lb, len(df_lb), lb_logo, lb_spon, lb_slogo, lb_ex)
        st.download_button("🏆 Download Sunday Winner Podium (.png)", pod_bytes, f"{active_league.lower()}-podium.png", "image/png", use_container_width=True)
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
                    st.session_state.update({"active_league": j_lg, "active_invite": j_cd, "next_tab": "🥊 Card"})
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
                    st.session_state.update({"active_user": nl_host, "active_pw": nl_pin, "active_league": nl_name, "active_invite": nc, "profile_confirmed": True, "next_tab": "🏟️ Host"})
                    st.rerun()
    else:
        apw = st.text_input("Admin Password", type="password")
        if apw == ADMIN_PASSWORD and supabase:
            render_full_admin_panel(all_fights, all_leagues, all_picks)

render_footer()
components.html("<script>const p=window.parent.document;const fix=()=>p.querySelectorAll('div[data-baseweb=\"select\"] input,[role=\"combobox\"]').forEach(i=>{i.setAttribute('readonly','true');i.setAttribute('inputmode','none');});fix();new MutationObserver(fix).observe(p.body,{childList:true,subtree:true});</script>", height=0)
