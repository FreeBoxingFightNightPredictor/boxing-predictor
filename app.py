elif selected_page == "🏆 Leaderboard":
    lh1, lh2 = st.columns([3, 1.1])
    lh1.subheader("Fight Night & Season Standings")
    if lh2.button("🔄 Refresh Standings", use_container_width=True, key="lb_refresh_btn"): st.rerun()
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
        f_lg = cm1.text_input("Enter Local Predictor Name:", value=qp_league, placeholder="e.g. REDLIONPUB").strip().upper() if picked_lb.startswith("🔍") else ("GLOBAL" if picked_lb == "🌍 Main Pro" else picked_lb.replace("🏠 ", "").strip().upper())
    else:
        b_opts = ["🌍 Main Pro", "🏠 Local Predictor"]
        b_mode = cm1.segmented_control("Which Predictor?", b_opts, default=b_opts[0], key="guest_lb_seg") or b_opts[0]
        f_lg = cm1.text_input("Enter Local Predictor Name:", value=(qp_league if qp_league != "GLOBAL" else ""), placeholder="e.g. REDLIONPUB").strip().upper() if b_mode.startswith("🏠") else "GLOBAL"
    if f_lg and f_lg != "GLOBAL" and f_lg in all_leagues and all_leagues[f_lg].get("prize_note"):
        st.info(f"🏆 **{f_lg} Prize / Bragging Rights:** {all_leagues[f_lg]['prize_note']} *(Handled offline by host)*")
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
            if t_frame.startswith("🏆") and not is_current_season(lk_s): continue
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
        ranks = []
        for i, sc in enumerate(scores_t):
            pos = scores_t.index(sc) + 1
            tied = scores_t.count(sc) > 1
            ranks.append(("👑 Joint #1" if tied else "👑 #1 Winner") if (pos == 1 and sc[0] > 0) else (f"T-#{pos}" if tied else f"#{pos}"))
        if df.loc[0, "Total Points"] > 0:
            p_cols = st.columns(min(3, len(df)))
            for idx, med in enumerate(["🥇 1st", "🥈 2nd", "🥉 3rd"][:len(p_cols)]):
                if df.loc[idx, "Total Points"] > 0: p_cols[idx].metric(f"{med} ({ranks[idx]})", df.loc[idx, "Player"], f"{df.loc[idx, 'Total Points']} pts • {df.loc[idx, 'Exact Calls']} exact")
        df.insert(0, "Rank", ranks)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("⚖️ **Tie-Breaker Order:** 1. Total Points → 2. Exact Calls → 3. Correct Winners (still level = shared joint rank).")
        if breakdown_rows:
            with st.expander("📊 Points Breakdown by Finished Bout", expanded=False): st.dataframe(pd.DataFrame(breakdown_rows), use_container_width=True, hide_index=True)
    else: st.info("No scored picks yet for this predictor/timeframe.")
