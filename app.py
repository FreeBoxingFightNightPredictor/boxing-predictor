import os
import uuid
import requests
import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from supabase import create_client
from better_profanity import profanity

st.set_page_config(page_title="Free Boxing Fight Night Predictor", page_icon="🥊", layout="wide")
profanity.load_censor_words()

# Hide GitHub icon & Streamlit top toolbar
st.markdown("""
    <style>
        #MainMenu {visibility: hidden;}
        header {visibility: hidden;}
        footer {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# --- 1. LOAD SECRETS ---
def get_secret(key, default=""):
    try:
        return str(st.secrets[key]).strip()
    except Exception:
        return str(os.environ.get(key, default)).strip()

SUPABASE_URL = get_secret("SUPABASE_URL").rstrip("/")
SUPABASE_KEY = get_secret("SUPABASE_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD", "RING2026")

supabase = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        st.error(f"Supabase connection error: {e}")

# --- 2. SCORING & VALIDATION HELPERS ---
def calculate_fight_points(pick, fight):
    if fight["status"] != "FINISHED" or not fight.get("actual_winner"):
        return 0, False

    w_pick = pick["pick_winner"]
    m_pick = pick.get("pick_method", "Winner Only")
    r_pick = pick.get("pick_round")

    w_act = fight["actual_winner"]
    m_act = fight.get("actual_method", "Official Result")
    r_act = fight.get("actual_round")

    if w_pick == "Draw" and w_act == "Draw":
        return 15, True

    if w_pick != w_act:
        return 0, False

    pts = 5
    perfect = False

    if m_act in ["KO/TKO", "Decision"] and m_pick == m_act:
        pts += 3
        if m_act == "KO/TKO" and r_pick == r_act:
            pts += 5
            perfect = True
        elif m_act == "Decision":
            perfect = True

    return pts, perfect

def is_locked(lock_iso):
    try:
        dt = datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
        return datetime.now(timezone.utc) >= dt
    except Exception:
        return False

def is_clean_name(text):
    clean_check = text.replace(" ", "").replace("_", "").replace("-", "")
    if len(text) < 3 or len(text) > 20 or not clean_check.isalnum():
        return False
    if profanity.contains_profanity(text):
        return False
    return True

def is_clean_text(text, max_len=40):
    if len(text) < 2 or len(text) > max_len:
        return False
    if profanity.contains_profanity(text):
        return False
    return True

# --- 3. CONFIRMATION POP-UP MODAL ---
@st.dialog("✅ Fight Card Picks Locked In!")
def show_confirmation_modal(player, league, picks_list):
    st.success(f"Your predictions are saved for **{player}** in league **{league}**!")
    st.write("Here is your official Fight Night slip:")
    for p in picks_list:
        method_txt = f" ({p['pick_method']})" if p["pick_method"] != "Draw" else ""
        round_txt = f" - Rd {p['pick_round']}" if p["pick_method"] == "KO/TKO" and p["pick_round"] else ""
        st.markdown(f"🥊 **{p['pick_winner']}**{method_txt}{round_txt}")
    st.caption("Click 'Edit My Picks' anytime before ringwalk if you change your mind.")
    if st.button("View My Locked-In Slip", type="primary", use_container_width=True):
        st.rerun()

# --- 4. DATABASE HELPERS ---
def get_fights():
    if not supabase:
        return []
    res = supabase.table("fights").select("*").order("lock_time", desc=True).execute()
    return res.data or []

def get_all_picks():
    if not supabase:
        return []
    res = supabase.table("picks").select("*").execute()
    return res.data or []

# --- 5. MAIN WEB APP & PAGE NAVIGATION ---
st.title("🥊 Free Boxing Fight Night Predictor")
st.write("**5 pts** Correct Winner • **+3 pts** Exact Method (KO/TKO or Decision) • **+5 pts** Exact KO Round • **15 pts** Draw!")

if not supabase:
    st.error("⚠️ Database not connected. Check `SUPABASE_URL` and `SUPABASE_KEY` in Streamlit Secrets.")

all_fights = get_fights()
all_picks = get_all_picks()

url_league = st.query_params.get("league", "GLOBAL").strip().upper() or "GLOBAL"
is_admin_view = st.query_params.get("admin") == "true"

nav_options = ["🎯 Make Fight Picks", "📋 My Current Picks", "🏆 Leaderboard"]
if is_admin_view:
    nav_options.append("⚙️ Promoter Admin")

if "next_page" in st.session_state:
    st.session_state["current_page"] = st.session_state.pop("next_page")

if "current_page" not in st.session_state or st.session_state["current_page"] not in nav_options:
    st.session_state["current_page"] = "🎯 Make Fight Picks"

selected_page = st.radio(
    "Navigation",
    nav_options,
    key="current_page",
    horizontal=True,
    label_visibility="collapsed"
)
st.divider()
# === PAGE 1: MAKE FIGHT PICKS ===
if selected_page == "🎯 Make Fight Picks":
    if not st.session_state.get("profile_confirmed"):
        st.subheader("Step 1: Confirm Your Player & League Details")
        with st.form("confirm_player_form"):
            c1, c2, c3, c4 = st.columns([2, 1.1, 1.3, 1.1])
            in_user = c1.text_input("Your Player Nickname", value=st.session_state.get("active_user", ""), placeholder="e.g. RingKing99").strip()
            in_pin = c2.text_input("Your 4-Digit PIN", value=st.session_state.get("active_pin", ""), max_chars=4, type="password", placeholder="1234").strip()
            in_league = c3.text_input("Mini-League Code", value=st.session_state.get("active_league", url_league)).strip().upper() or "GLOBAL"
            in_lpin = c4.text_input(
                "League PIN (If Private)",
                value=st.session_state.get("active_league_pin", ""),
                max_chars=4,
                type="password",
                placeholder="Blank if GLOBAL"
            ).strip()

            st.caption("🔒 **Your PIN** locks your nickname. Leave League Code as **GLOBAL** (no League PIN needed), or enter a custom **Mini-League Code + 4-digit League PIN** to create/join a private league.")
            submitted = st.form_submit_button("✅ Confirm Details & Open Fight Card", type="primary", use_container_width=True)

        if submitted:
            existing_rows = [p for p in all_picks if p["username"].lower() == in_user.lower()]
            saved_pin = existing_rows[0].get("pin") if existing_rows else None

            league_rows = [p for p in all_picks if p.get("league_code", "GLOBAL").upper() == in_league and p.get("league_pin")]
            saved_league_pin = league_rows[0].get("league_pin") if league_rows else None

            if not is_clean_name(in_user):
                st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
            elif len(in_pin) != 4 or not in_pin.isdigit():
                st.error("⚠️ Please enter a 4-digit number PIN (e.g. `1234`) to protect your nickname.")
            elif saved_pin and saved_pin != "0000" and in_pin != saved_pin:
                st.error(f"🔒 Nickname **{in_user}** is already taken! Enter the matching **4-digit PIN** to unlock your account, or pick a different nickname.")
            elif not is_clean_name(in_league):
                st.error("⚠️ Mini-League code must be 3–20 clean characters.")
            elif in_league != "GLOBAL" and (len(in_lpin) != 4 or not in_lpin.isdigit()):
                st.error("⚠️ Private Mini-Leagues require a 4-digit number League PIN (or change League Code back to `GLOBAL`).")
            elif in_league != "GLOBAL" and saved_league_pin and in_lpin != saved_league_pin:
                st.error(f"🔒 Mini-League **{in_league}** already exists with a different League PIN! Check the code with your group.")
            else:
                st.session_state["active_user"] = in_user
                st.session_state["active_pin"] = in_pin
                st.session_state["active_league"] = in_league
                st.session_state["active_league_pin"] = "" if in_league == "GLOBAL" else in_lpin
                st.session_state["profile_confirmed"] = True
                st.rerun()

    else:
        username = st.session_state["active_user"]
        user_pin = st.session_state["active_pin"]
        league_code = st.session_state["active_league"]
        league_pin = st.session_state["active_league_pin"]

        bar_l, bar_r = st.columns([3.5, 1])
        bar_l.success(f"✅ Confirmed Player: **{username}**  |  Mini-League: **{league_code}**")
        if bar_r.button("🔄 Change Player / League", use_container_width=True):
            st.session_state["profile_confirmed"] = False
            st.rerun()

        pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
        local_fights = [f for f in all_fights if league_code != "GLOBAL" and (f.get("league_scope") or "").upper() == league_code]

        # Separate Main Pro Card vs. Local League Card toggle
        if league_code != "GLOBAL":
            card_choice = st.radio(
                "Select Fight Card to View:",
                [f"🌍 Main Pro Fights ({len(pro_fights)})", f"🏠 {league_code} Local Fights ({len(local_fights)})"],
                horizontal=True
            )
            visible_fights = local_fights if card_choice.startswith("🏠") else pro_fights
        else:
            visible_fights = pro_fights

        if not visible_fights:
            if league_code != "GLOBAL" and card_choice.startswith("🏠"):
                st.info(f"No local bouts added yet for **{league_code}**. Go to **📋 My Current Picks** -> **Private League Host** to add local fights!")
            else:
                st.info("No upcoming pro fights listed right now—check back soon!")
        else:
            existing_rows = [p for p in all_picks if p["username"].lower() == username.lower()]
            user_picks = {p["fight_id"]: p for p in existing_rows}
            rows_to_save = []

            st.subheader("Step 2: Pick Your Winners")
            for f in visible_fights:
                with st.container(border=True):
                    scope_tag = f" • 🏠 {league_code} Local Bout" if (f.get("league_scope") or "GLOBAL").upper() != "GLOBAL" else ""
                    ko_display = f["lock_time"].replace("T", " ")[:16] + " UTC"
                    st.caption(f"📅 {f['event_name']} • Ringwalk: {ko_display}{scope_tag}")
                    st.subheader(f"{f['fighter_a']}  vs  {f['fighter_b']}")

                    locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
                    existing = user_picks.get(f["id"], {})

                    if locked:
                        pts = 0
                        if existing:
                            pts, _ = calculate_fight_points(existing, f)
                            m_txt = f" via {existing['pick_method']}" if existing.get("pick_method") not in [None, "Winner", "Winner Only"] else ""
                            rd_txt = f" (Rd {existing['pick_round']})" if existing.get("pick_method") == "KO/TKO" and existing.get("pick_round") else ""
                            st.write(f"Your Pick: **{existing['pick_winner']}{m_txt}{rd_txt}**")
                        else:
                            st.write("No pick submitted before ringwalk.")

                        if f["status"] == "FINISHED":
                            act_m = f.get("actual_method", "Official Result")
                            m_res = f" by {act_m}" if act_m in ["KO/TKO", "Decision"] else ""
                            r_res = f" Rd {f['actual_round']}" if act_m == "KO/TKO" and f.get("actual_round") else ""
                            st.success(f"Official Result: **{f['actual_winner']}{m_res}{r_res}** | You scored **+{pts} pts**")
                        else:
                            st.warning("🔒 Ringwalk reached — picks locked!")
                    else:
                        col_w, col_m, col_r = st.columns([2, 2, 1])
                        winner_opts = [f["fighter_a"], f["fighter_b"], "Draw"]
                        def_w = winner_opts.index(existing["pick_winner"]) if existing.get("pick_winner") in winner_opts else 0
                        pick_w = col_w.selectbox("Who Wins?", winner_opts, index=def_w, key=f"w_{f['id']}")

                        method_opts = ["KO/TKO", "Decision"]
                        def_m = method_opts.index(existing["pick_method"]) if existing.get("pick_method") in method_opts else 0
                        pick_m = col_m.selectbox("Exact Method (+3 pts)", method_opts, index=def_m, key=f"m_{f['id']}", disabled=(pick_w == "Draw"))

                        if pick_w == "Draw":
                            pick_m = "Draw"
                            pick_r = None
                            col_r.write("—")
                        elif pick_m == "KO/TKO":
                            def_r = int(existing["pick_round"]) if existing.get("pick_round") else 6
                            pick_r = col_r.number_input("Exact Round (+5 pts)", min_value=1, max_value=12, value=def_r, key=f"r_{f['id']}")
                        else:
                            pick_r = None
                            col_r.write("Points")

                        rows_to_save.append({
                            "username": username,
                            "pin": user_pin,
                            "league_code": league_code,
                            "league_pin": league_pin,
                            "fight_id": f["id"],
                            "pick_winner": pick_w,
                            "pick_method": pick_m,
                            "pick_round": pick_r
                        })

            if rows_to_save and st.button("Lock In My Fight Card Picks", type="primary", use_container_width=True):
                if supabase:
                    supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id").execute()
                    st.session_state["confirm_popup"] = {
                        "player": username,
                        "league": league_code,
                        "picks": rows_to_save
                    }
                    st.session_state["next_page"] = "📋 My Current Picks"
                    st.rerun()

    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(popup_data["player"], popup_data["league"], popup_data["picks"])
# === PAGE 2: MY CURRENT PICKS & PRIVATE LEAGUE HOST CONTROLS ===
elif selected_page == "📋 My Current Picks":
    st.subheader("📋 My Current Locked-In Picks")

    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(popup_data["player"], popup_data["league"], popup_data["picks"])

    mc1, mc2 = st.columns([2, 1])
    check_user = mc1.text_input("Player Nickname", value=st.session_state.get("active_user", ""), key="check_user_box").strip()
    check_pin = mc2.text_input("Your 4-Digit PIN", value=st.session_state.get("active_pin", ""), max_chars=4, type="password", key="check_pin_box").strip()

    if not check_user:
        st.info("👆 Enter your nickname and 4-digit PIN above to view your slip or manage local mini-league fights.")
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == check_user.lower()]
        stored_pin = my_rows[0].get("pin") if my_rows else st.session_state.get("active_pin")

        if my_rows and stored_pin and stored_pin != "0000" and check_pin != stored_pin:
            st.warning(f"🔒 Enter the correct **4-digit PIN** for **{check_user}** to view or edit your picks.")
        elif not my_rows and not st.session_state.get("profile_confirmed"):
            st.info(f"No picks found yet for **{check_user}**.")
            if st.button("🎯 Go Make Your Picks", type="primary"):
                st.session_state["next_page"] = "🎯 Make Fight Picks"
                st.rerun()
        else:
            active_lg = my_rows[0].get("league_code", "GLOBAL") if my_rows else st.session_state.get("active_league", "GLOBAL")
            active_lpin = my_rows[0].get("league_pin", "") if my_rows else st.session_state.get("active_league_pin", "")

            st.session_state["active_user"] = check_user
            st.session_state["active_pin"] = check_pin
            st.session_state["active_league"] = active_lg
            st.session_state["active_league_pin"] = active_lpin
            st.session_state["profile_confirmed"] = True

            fight_lookup = {f["id"]: f for f in all_fights}

            top_l, top_r = st.columns([3, 1.2])
            top_l.success(f"Active Slip for **{check_user}** (Mini-League: **{active_lg}**)")
            if top_r.button("✏️ Edit My Picks", type="primary", use_container_width=True):
                st.session_state["next_page"] = "🎯 Make Fight Picks"
                st.rerun()

            if not my_rows:
                st.info("You haven't locked in picks yet—click **Edit My Picks** above or add local bouts below first!")

            for p in my_rows:
                f = fight_lookup.get(p["fight_id"])
                if not f:
                    continue
                with st.container(border=True):
                    locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
                    m_txt = f" via **{p['pick_method']}**" if p.get("pick_method") not in [None, "Winner", "Winner Only"] else ""
                    rd_txt = f" (Round {p['pick_round']})" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""

                    col_info, col_status = st.columns([3, 1.5])
                    col_info.markdown(f"**{f['fighter_a']} vs {f['fighter_b']}**")
                    col_info.write(f"Your Prediction: **{p['pick_winner']}**{m_txt}{rd_txt}")

                    if f["status"] == "FINISHED":
                        pts, _ = calculate_fight_points(p, f)
                        col_status.success(f"Finished (+{pts} pts)")
                    elif locked:
                        col_status.warning("🔒 Locked (In Play)")
                    else:
                        col_status.info("🟢 Open to Edit")

            # --- PRIVATE MINI-LEAGUE CUSTOM FIGHT CREATOR ---
            if active_lg != "GLOBAL":
                st.divider()
                with st.expander(f"🥊 Private League Host ({active_lg}): Add & Grade Local Fights", expanded=False):
                    st.caption("Custom bouts added here only appear for players inside your private Mini-League.")
                    host_lpin = st.text_input("Confirm 4-Digit League PIN to Unlock Host Tools", max_chars=4, type="password", key="host_lpin_input").strip()

                    if host_lpin and host_lpin == active_lpin and supabase:
                        st.markdown("##### ➕ Add a Local / Custom Bout")
                        with st.form("private_league_add_fight"):
                            ev_name = st.text_input("Event / Show Name", placeholder="e.g. Essex Amateur Club Show")
                            fc1, fc2 = st.columns(2)
                            fa = fc1.text_input("Fighter A (Red Corner)", placeholder="e.g. Billy Smith")
                            fb = fc2.text_input("Fighter B (Blue Corner)", placeholder="e.g. Tommy Jones")
                            fd1, fd2 = st.columns(2)
                            f_date = fd1.date_input("Fight Date")
                            f_time = fd2.time_input("Ringwalk Lock Time (UTC)")

                            if st.form_submit_button("Add Bout to My Mini-League", type="primary"):
                                if not (is_clean_text(ev_name) and is_clean_text(fa) and is_clean_text(fb)):
                                    st.error("⚠️ Please enter clean, valid names (2–40 characters, no profanity).")
                                else:
                                    lock_iso = datetime.combine(f_date, f_time).replace(tzinfo=timezone.utc).isoformat()
                                    custom_id = f"custom-{active_lg.lower()}-{uuid.uuid4().hex[:8]}"
                                    supabase.table("fights").insert({
                                        "id": custom_id,
                                        "event_name": ev_name.strip(),
                                        "fighter_a": fa.strip(),
                                        "fighter_b": fb.strip(),
                                        "lock_time": lock_iso,
                                        "status": "OPEN",
                                        "league_scope": active_lg
                                    }).execute()
                                    st.success(f"Added **{fa} vs {fb}** to **{active_lg}**! Go to Make Fight Picks to enter your prediction.")
                                    st.rerun()

                        local_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] != "FINISHED"]
                        if local_open:
                            st.markdown("##### 🏆 Grade Finished Local Bout")
                            sel_local = st.selectbox("Select Local Bout", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in local_open])
                            t_suffix = sel_local.split("(")[-1].replace(")", "")
                            t_fight = next(f for f in local_open if f["id"].endswith(t_suffix))

                            lc1, lc2, lc3 = st.columns([2, 2, 1])
                            lw = lc1.selectbox("Official Winner", [t_fight["fighter_a"], t_fight["fighter_b"], "Draw"], key="loc_w")
                            lm = lc2.selectbox("Method", ["KO/TKO", "Decision", "Draw"], key="loc_m")
                            lr = lc3.number_input("Round", min_value=1, max_value=12, value=3, key="loc_r")

                            if st.button("Publish Local Result", key="pub_local_btn"):
                                supabase.table("fights").update({
                                    "status": "FINISHED",
                                    "actual_winner": lw,
                                    "actual_method": lm,
                                    "actual_round": lr if lm == "KO/TKO" else None
                                }).eq("id", t_fight["id"]).execute()
                                st.success("Local bout graded and leaderboard updated!")
                                st.rerun()
                    elif host_lpin:
                        st.error("Incorrect 4-digit League PIN.")
# === PAGE 3: LEADERBOARD ===
elif selected_page == "🏆 Leaderboard":
    st.subheader("Fight Night & Season Standings")
    default_filter = "" if url_league == "GLOBAL" else url_league
    filter_lg = st.text_input("Filter by Mini-League Code (Leave blank for Everyone)", value=default_filter).strip().upper()
    fight_map = {f["id"]: f for f in all_fights}
    board = {}

    for p in all_picks:
        if filter_lg and p.get("league_code", "GLOBAL").upper() != filter_lg:
            continue
        user = p["username"]
        if user not in board:
            board[user] = {"Player": user, "League": p.get("league_code", "GLOBAL"), "Exact Calls": 0, "Total Points": 0}

        f = fight_map.get(p["fight_id"])
        if f and f["status"] == "FINISHED":
            pts, is_exact = calculate_fight_points(p, f)
            board[user]["Total Points"] += pts
            if is_exact:
                board[user]["Exact Calls"] += 1

    if board:
        df = pd.DataFrame(list(board.values())).sort_values(by=["Total Points", "Exact Calls"], ascending=False)
        df.insert(0, "Rank", range(1, len(df) + 1))
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No scored picks yet—results appear here automatically as soon as fights finish!")

# === PAGE 4: HIDDEN ADMIN PANEL ===
elif selected_page == "⚙️ Promoter Admin":
    st.subheader("Bonus Round Grader & Moderation")
    pwd = st.text_input("Admin Password", type="password")

    if pwd == ADMIN_PASSWORD and supabase:
        st.markdown("#### 1. Add Exact Method & Round Bonus (Optional)")
        st.caption("Winners are graded automatically every 6 hours. Use this anytime to award +3 Method and +5 Round bonus points.")
        if all_fights:
            sel_label = st.selectbox("Select Fight", [f"{f['fighter_a']} vs {f['fighter_b']} [{f['status']}] ({f['id'][:8]})" for f in all_fights])
            target_id = sel_label.split("(")[-1].replace(")", "")
            target_f = next(f for f in all_fights if f["id"].startswith(target_id))

            def_w = [target_f["fighter_a"], target_f["fighter_b"], "Draw"].index(target_f["actual_winner"]) if target_f.get("actual_winner") in [target_f["fighter_a"], target_f["fighter_b"], "Draw"] else 0
            act_w = st.selectbox("Official Winner", [target_f["fighter_a"], target_f["fighter_b"], "Draw"], index=def_w)
            act_m = st.selectbox("Winning Method", ["KO/TKO", "Decision", "Draw"])
            act_r = st.number_input("Stoppage Round (if KO/TKO)", min_value=1, max_value=12, value=int(target_f["actual_round"]) if target_f.get("actual_round") else 7)

            if st.button("Save Official Result & Bonus Points", type="primary"):
                supabase.table("fights").update({
                    "status": "FINISHED",
                    "actual_winner": act_w,
                    "actual_method": act_m,
                    "actual_round": act_r if act_m == "KO/TKO" else None
                }).eq("id", target_f["id"]).execute()
                st.success("Bonus points and official result updated!")
                st.rerun()

        st.divider()
        with st.expander("2. Moderate Leaderboard (Remove Offensive Player)"):
            all_users = sorted(list({p["username"] for p in all_picks}))
            if all_users:
                bad_user = st.selectbox("Select Nickname to Delete", all_users)
                if st.button("🗑️ Delete All Picks for Selected Player"):
                    supabase.table("picks").delete().eq("username", bad_user).execute()
                    st.success(f"Removed {bad_user} from the leaderboard!")
                    st.rerun()
            else:
                st.info("No players on the board yet.")

st.divider()
st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org")
