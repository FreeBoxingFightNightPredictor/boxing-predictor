import time
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st

from scoring import is_double_points_fight, format_fight_times, calculate_fight_points
from media import get_default_brand_logo_b64, unpack_league_branding, get_all_sponsors, generate_qr_png_bytes
from auth_db import get_league_roster

APP_SHARE_URL = "https://uk-boxing-predictor." + "streamlit.app"

def render_tv_mode(league_code, all_fights, all_leagues, all_picks, fight_lookup):
    lg_code = (league_code or "GLOBAL").strip().upper()
    lg_obj = all_leagues.get(lg_code, {})
    inv_code = lg_obj.get("invite_code", "")
    prize, logo_b64, spon, slogo_b64, extra_sp, hof = unpack_league_branding(lg_obj.get("prize_note", ""))
    badge_b64 = logo_b64 or get_default_brand_logo_b64()

    st.markdown(
        """
        <style>
        .block-container { max-width: 1180px !important; padding-top: 0.7rem !important; }
        .tv-hdr {
            display: flex; align-items: center; justify-content: space-between; gap: 16px;
            background: linear-gradient(135deg, #0b0e14 0%, #181f2e 60%, #2a1a0c 100%);
            border: 2px solid #d4af37; border-radius: 16px; padding: 14px 20px; margin-bottom: 14px;
        }
        .tv-row {
            display: flex; justify-content: space-between; align-items: center;
            background: #0d121c; border: 1.5px solid #263044; border-radius: 14px;
            padding: 12px 18px; margin-bottom: 9px;
        }
        .tv-row-top {
            background: linear-gradient(90deg, #2b200a 0%, #141926 100%);
            border: 2px solid #e5c158;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    title_lbl = "MAIN PRO" if "GLOBAL" in lg_code else lg_code
    prize_html = f"<div style='font-size:15px;color:#fde68a;font-weight:800;margin-top:3px;'>🏆 PRIZE: {prize}</div>" if prize else ""
    st.markdown(
        f"<div class='tv-hdr'>"
        f"<div style='display:flex;align-items:center;gap:16px;'>"
        f"<img src='data:image/png;base64,{badge_b64}' style='width:68px;height:68px;border-radius:14px;border:1.5px solid #d4af37;'>"
        f"<div><div style='font-size:26px;font-weight:900;color:#e5c158;letter-spacing:0.6px;'>{title_lbl} LIVE STANDINGS</div>"
        f"<div style='font-size:13.5px;color:#cbd5e1;'>Final Bell Fight Night Predictor • Live Venue Leaderboard</div>{prize_html}</div>"
        f"</div>"
        f"<div style='text-align:right;font-size:13px;color:#94a3b8;'>Updated {datetime.now(ZoneInfo('Europe/London')).strftime('%H:%M')} UK</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    c_main, c_side = st.columns([2.5, 1.1])
    with c_main:
        board = {m: {"Player": m, "Winners": 0, "Exact": 0, "Points": 0} for m in (get_league_roster(lg_code, all_leagues, all_picks) if "GLOBAL" not in lg_code else [])}
        for p in all_picks:
            if (p.get("league_code") or "GLOBAL").upper() != lg_code:
                continue
            ek = next((k for k in board if k.lower() == p["username"].lower()), p["username"])
            board.setdefault(ek, {"Player": ek, "Winners": 0, "Exact": 0, "Points": 0})
            f_obj = fight_lookup.get(p["fight_id"], {})
            if f_obj and (f_obj.get("status") or "").upper() == "FINISHED":
                pts, ex = calculate_fight_points(p, f_obj)
                board[ek]["Points"] += pts
                board[ek]["Exact"] += 1 if ex else 0
                board[ek]["Winners"] += 1 if pts > 0 else 0

        if board:
            df_tv = pd.DataFrame(list(board.values())).sort_values(by=["Points", "Exact", "Winners", "Player"], ascending=[False, False, False, True]).reset_index(drop=True)
            medals = ["🥇", "🥈", "🥉"]
            for idx, r in df_tv.head(10).iterrows():
                rk = medals[idx] if idx < 3 else f"#{idx + 1}"
                cls = "tv-row tv-row-top" if idx == 0 and r["Points"] > 0 else "tv-row"
                st.markdown(
                    f"<div class='{cls}'>"
                    f"<div style='font-size:21px;font-weight:900;color:#fff;'>{rk} &nbsp; {r['Player']}</div>"
                    f"<div style='display:flex;align-items:center;gap:20px;'>"
                    f"<span style='font-size:15px;color:#94a3b8;font-weight:700;'>🎯 {r['Exact']} Exact &nbsp;•&nbsp; ✅ {r['Winners']} Wins</span>"
                    f"<span style='font-size:23px;font-weight:900;color:#e5c158;'>{r['Points']} PTS</span>"
                    f"</div></div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("Waiting for players to scan the QR code and lock in their picks!")

    with c_side:
        join_url = f"{APP_SHARE_URL}/?league={lg_code}&code={inv_code}" if ("GLOBAL" not in lg_code and inv_code) else APP_SHARE_URL
        st.markdown("<div style='background:#0d121c;border:1.5px solid #d4af37;border-radius:16px;padding:14px;text-align:center;'>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:15px;font-weight:900;color:#e5c158;margin-bottom:8px;'>📲 SCAN TO JOIN FREE</div>", unsafe_allow_html=True)
        st.image(generate_qr_png_bytes(join_url, badge_b64), use_container_width=True)
        if "GLOBAL" not in lg_code and inv_code:
            st.markdown(f"<div style='font-size:14px;font-weight:800;color:#fff;margin-top:6px;'>Code: <span style='color:#e5c158;'>{inv_code}</span></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        sponsors = get_all_sponsors(spon, slogo_b64, extra_sp)
        if sponsors:
            sp = sponsors[int(time.time() // 15) % len(sponsors)]
            st.markdown("<div style='background:#151924;border:1.5px solid rgba(212,175,55,0.5);border-radius:14px;padding:12px;margin-top:12px;text-align:center;'>", unsafe_allow_html=True)
            st.markdown("<div style='font-size:11px;color:#94a3b8;font-weight:800;letter-spacing:0.5px;'>OFFICIAL SPONSOR</div>", unsafe_allow_html=True)
            if sp.get("logo"):
                st.image(f"data:image/png;base64,{sp['logo']}", width=110)
            if sp.get("text"):
                st.markdown(f"<div style='font-size:15px;font-weight:800;color:#e5c158;margin-top:4px;'>{sp['text']}</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        if st.button("⬅️ Exit TV Mode", use_container_width=True):
            st.query_params.clear()
            st.rerun()
