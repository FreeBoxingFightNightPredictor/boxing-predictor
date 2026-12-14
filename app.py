import os
import requests
import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from supabase import create_client
from better_profanity import profanity

st.set_page_config(page_title="Free Boxing Fight Night Predictor", page_icon="🥊", layout="wide")
profanity.load_censor_words()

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

# --- 2. BOXING SCORING & LOCKOUT LOGIC ---
def calculate_fight_points(pick, fight):
    if fight["status"] != "FINISHED" or not fight.get("actual_winner"):
        return 0, False

    w_pick = pick["pick_winner"]
    m_pick = pick["pick_method"]
    r_pick = pick.get("pick_round")

    w_act = fight["actual_winner"]
    m_act = fight["actual_method"]
    r_act = fight["actual_round"]

    if w_pick == "Draw" and w_act == "Draw":
        return 15, True

    if w_pick != w_act:
        return 0, False

    pts = 5
    perfect = False

    if m_pick == m_act:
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

# --- 3. DATABASE HELPERS ---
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

# --- 4. MAIN WEB APP ---
st.title("🥊 Free Boxing Fight Night Predictor")
st.write("**5 pts** Correct Winner • **+3 pts** Exact Method (KO/TKO or Decision) • **+5 pts** Exact KO Round • **15 pts** Draw!")

if not supabase:
    st.error("⚠️ Database not connected. Check `SUPABASE_URL` and `SUPABASE_KEY` in Streamlit Secrets.")

fights = get_fights()
all_picks = get_all_picks()

# Hide Admin tab unless ?admin=true is in the URL
is_admin_view = st.query_params.get("admin") == "true"

if is_admin_view:
    tab_play, tab_board, tab_admin = st.tabs(["🎯 Make Fight Picks", "🏆 Leaderboard", "⚙️ Promoter Admin"])
else:
    tab_play, tab_board = st.tabs(["🎯 Make Fight Picks", "🏆 Leaderboard"])
    tab_admin = None
# === TAB 1: PLAYER PICKS ===
with tab_play:
    c1, c2 = st.columns([2, 1])
    username = c1.text_input("Your Player Nickname", placeholder="e.g. WithamLeftHook").strip()
    league_code = c2.text_input("Mini-League Code", value="GLOBAL").strip().upper() or "GLOBAL"

    if not username:
        st.info("👆 Type your nickname above to load the upcoming fight card.")
    elif not fights:
        st.info("No upcoming fights listed right now—check back soon for the next Fight Night card!")
    else:
        user_picks = {p["fight_id"]: p for p in all_picks if p["username"].lower() == username.lower()}
        rows_to_save = []

        for f in fights:
            with st.container(border=True):
                ko_display = f["lock_time"].replace("T", " ")[:16] + " UTC"
                st.caption(f"📅 {f['event_name']} • Ringwalk: {ko_display}")
                st.subheader(f"{f['fighter_a']}  vs  {f['fighter_b']}")

                locked = f["status"] != "OPEN" or is_locked(f["lock_time"])
                existing = user_picks.get(f["id"], {})

                if locked:
                    pts = 0
                    if existing:
                        pts, _ = calculate_fight_points(existing, f)
                        rd_txt = f" (Rd {existing['pick_round']})" if existing.get("pick_method") == "KO/TKO" else ""
                        st.write(f"Your Pick: **{existing['pick_winner']}** via **{existing['pick_method']}{rd_txt}**")
                    else:
                        st.write("No pick submitted before ringwalk.")

                    if f["status"] == "FINISHED":
                        res_rd = f" Rd {f['actual_round']}" if f.get("actual_method") == "KO/TKO" else ""
                        st.success(f"Official Result: **{f['actual_winner']}** by **{f['actual_method']}{res_rd}** | You scored **+{pts} pts**")
                    else:
                        st.warning("🔒 Ringwalk reached — picks locked!")
                else:
                    col_w, col_m, col_r = st.columns([2, 2, 1])
                    winner_opts = [f["fighter_a"], f["fighter_b"], "Draw"]
                    def_w = winner_opts.index(existing["pick_winner"]) if existing.get("pick_winner") in winner_opts else 0
                    pick_w = col_w.selectbox("Who Wins?", winner_opts, index=def_w, key=f"w_{f['id']}")

                    method_opts = ["KO/TKO", "Decision"]
                    def_m = method_opts.index(existing["pick_method"]) if existing.get("pick_method") in method_opts else 0
                    pick_m = col_m.selectbox("Method of Victory", method_opts, index=def_m, key=f"m_{f['id']}", disabled=(pick_w == "Draw"))

                    if pick_w == "Draw":
                        pick_m = "Draw"
                        pick_r = None
                        col_r.write("—")
                    elif pick_m == "KO/TKO":
                        def_r = int(existing["pick_round"]) if existing.get("pick_round") else 6
                        pick_r = col_r.number_input("KO Round", min_value=1, max_value=12, value=def_r, key=f"r_{f['id']}")
                    else:
                        pick_r = None
                        col_r.write("12 Rds")

                    rows_to_save.append({
                        "username": username,
                        "league_code": league_code,
                        "fight_id": f["id"],
                        "pick_winner": pick_w,
                        "pick_method": pick_m,
                        "pick_round": pick_r
                    })

        if rows_to_save and st.button("Lock In My Fight Card Picks", type="primary", use_container_width=True):
            if not is_clean_name(username):
                st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
            elif not is_clean_name(league_code):
                st.error("⚠️ Mini-League code must be 3–20 clean characters.")
            elif supabase:
                supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id").execute()
                st.success(f"Picks locked in for **{username}** (League: **{league_code}**)!")
                st.rerun()

# === TAB 2: LEADERBOARD ===
with tab_board:
    st.subheader("Fight Night & Season Standings")
    filter_lg = st.text_input("Filter by Mini-League Code (Leave blank for Everyone)", value="").strip().upper()
    fight_map = {f["id"]: f for f in fights}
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
        st.info("No scored picks yet—results appear here as soon as fights finish!")
# === TAB 3: HIDDEN ADMIN PANEL ===
if tab_admin:
    with tab_admin:
        st.subheader("Manage Fight Cards & Grade Results")
        pwd = st.text_input("Admin Password", type="password")

        if pwd == ADMIN_PASSWORD and supabase:
            st.markdown("#### 1. Auto-Import Upcoming Pro Bouts (1-Click)")
            if st.button("🔄 Fetch Upcoming Fights from API", type="primary"):
                if not ODDS_API_KEY:
                    st.error("Add `ODDS_API_KEY` in Streamlit Secrets first.")
                else:
                    api_url = "https://api." + "the-odds-api.com" + "/v4/sports/boxing_boxing/events"
                    res = requests.get(api_url, params={"apiKey": ODDS_API_KEY}, timeout=10)
                    if res.status_code == 200:
                        events = res.json()
                        added = 0
                        existing_ids = {f["id"] for f in fights}
                        for ev in events:
                            if ev["id"] not in existing_ids:
                                supabase.table("fights").insert({
                                    "id": ev["id"],
                                    "event_name": "Pro Boxing Fight Night",
                                    "fighter_a": ev["home_team"],
                                    "fighter_b": ev["away_team"],
                                    "lock_time": ev["commence_time"],
                                    "status": "OPEN"
                                }).execute()
                                added += 1
                        st.success(f"Imported {added} new upcoming fights automatically!")
                        st.rerun()
                    else:
                        st.error(f"API error {res.status_code}: {res.text}")

            st.divider()
            st.markdown("#### 2. Enter Official Result (Updates Leaderboard Instantly)")
            open_fights = [f for f in fights if f["status"] != "FINISHED"]
            if open_fights:
                sel_label = st.selectbox("Select Fight to Grade", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][:8]})" for f in open_fights])
                target_id = sel_label.split("(")[-1].replace(")", "")
                target_f = next(f for f in open_fights if f["id"].startswith(target_id))

                act_w = st.selectbox("Official Winner", [target_f["fighter_a"], target_f["fighter_b"], "Draw"])
                act_m = st.selectbox("Winning Method", ["KO/TKO", "Decision", "Draw"])
                act_r = st.number_input("Stoppage Round (if KO/TKO)", min_value=1, max_value=12, value=7)

                if st.button("Publish Result & Update Leaderboard"):
                    supabase.table("fights").update({
                        "status": "FINISHED",
                        "actual_winner": act_w,
                        "actual_method": act_m,
                        "actual_round": act_r if act_m == "KO/TKO" else None
                    }).eq("id", target_f["id"]).execute()
                    st.success("Result saved and leaderboard updated!")
                    st.rerun()
            else:
                st.info("No open fights waiting for results.")

            st.divider()
            with st.expander("3. Add a Custom / Local Fight Manually"):
                with st.form("manual_fight_form"):
                    f_id = st.text_input("Unique Fight ID (e.g. local-bout-1)")
                    ev_name = st.text_input("Event Name (e.g. York Hall Fight Night)")
                    fa = st.text_input("Fighter A")
                    fb = st.text_input("Fighter B")
                    lock_str = st.text_input("Ringwalk Lock Time (UTC ISO)", value="2026-12-19T22:00:00+00:00")
                    if st.form_submit_button("Add Custom Fight"):
                        supabase.table("fights").upsert({
                            "id": f_id.strip(), "event_name": ev_name.strip(),
                            "fighter_a": fa.strip(), "fighter_b": fb.strip(),
                            "lock_time": lock_str.strip(), "status": "OPEN"
                        }).execute()
                        st.success("Custom fight added!")
                        st.rerun()

            with st.expander("4. Moderate Leaderboard (Remove Player)"):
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
