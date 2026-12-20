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

