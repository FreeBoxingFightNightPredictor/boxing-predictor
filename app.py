import os
import uuid
import random
import string
import hashlib
import urllib.parse
import requests
import streamlit as st
import pandas as pd
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from supabase import create_client
from better_profanity import profanity

# ==========================================
# 1. PAGE CONFIG & FIGHT NIGHT STYLING
# ==========================================
st.set_page_config(
    page_title="Free Boxing Fight Night Predictor",
    page_icon="🥊",
    layout="wide"
)
profanity.load_censor_words()

st.markdown("""
<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px;
    border-color: rgba(255, 255, 255, 0.15);
}
.promo-box {
    background: linear-gradient(135deg, #1e1e26 0%, #2a1818 100%);
    border: 1px solid #d97706;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 12px 0;
}
.promo-box a {
    color: #fbbf24;
    font-weight: 700;
    text-decoration: none;
}
.invite-hero {
    background: linear-gradient(135deg, #14261c 0%, #1e293b 100%);
    border: 2px solid #22c55e;
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 16px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. SECRETS & SUPABASE CONNECTION
# ==========================================
def get_secret(key, default=""):
    try:
        return str(st.secrets[key]).strip()
    except Exception:
        return str(os.environ.get(key, default)).strip()

SUPABASE_URL = get_secret("SUPABASE_URL").rstrip("/")
SUPABASE_KEY = get_secret("SUPABASE_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD", "RING2026")

# Optional UK Affiliate & App URL Config (Set in Streamlit Secrets when ready)
APP_SHARE_URL = get_secret("APP_SHARE_URL", "https://streamlit.io").rstrip("/")
AFFILIATE_TITLE = get_secret("AFFILIATE_TITLE", "")
AFFILIATE_TEXT = get_secret("AFFILIATE_TEXT", "")
AFFILIATE_URL = get_secret("AFFILIATE_URL", "")

supabase = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        st.error(f"Supabase connection error: {e}")

# ==========================================
# 3. HELPER, RECOVERY & SCORING FUNCTIONS
# ==========================================
def hash_pw(password):
    if not password:
        return ""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def normalize_recovery(word):
    if not word:
        return ""
    return word.strip().lower()

def pack_pin_and_recovery(password, recovery_word=""):
    """Stores 'pw_hash|rec_hash' in existing 'pin' column (zero schema changes needed)."""
    pw_h = hash_pw(password)
    rec_norm = normalize_recovery(recovery_word)
    if rec_norm:
        return f"{pw_h}|{hash_pw(rec_norm)}"
    return pw_h

def unpack_pin_and_recovery(stored_val):
    if not stored_val:
        return "", ""
    if "|" in stored_val:
        parts = stored_val.split("|", 1)
        return parts[0], parts[1]
    return stored_val, ""

def check_pw(plain_pw, stored_val):
    if not stored_val or stored_val == "0000":
        return True
    stored_pw_hash, _ = unpack_pin_and_recovery(stored_val)
    return hash_pw(plain_pw) == stored_pw_hash or plain_pw == stored_pw_hash

def check_recovery_word(plain_word, stored_val):
    if not plain_word or not stored_val:
        return False
    _, stored_rec_hash = unpack_pin_and_recovery(stored_val)
    if not stored_rec_hash:
        return False
    return hash_pw(normalize_recovery(plain_word)) == stored_rec_hash

def has_recovery_set(stored_val):
    _, stored_rec_hash = unpack_pin_and_recovery(stored_val)
    return bool(stored_rec_hash)

def generate_invite_code():
    chars = string.ascii_uppercase + string.digits
    code = "".join(random.choices(chars, k=6))
    return f"BOX-{code}"

def build_local_invite_link(league_name, invite_code):
    """Builds a direct deep-link URL that opens the one-step VIP invite screen."""
    base = APP_SHARE_URL.split("?")[0].rstrip("/")
    params = urllib.parse.urlencode({
        "embed": "true",
        "league": league_name.strip().upper(),
        "code": invite_code.strip().upper()
    })
    return f"{base}/?{params}"

def build_qr_image_url(target_url, size=240):
    """Generates a crisp QR code image URL with zero extra pip dependencies."""
    encoded = urllib.parse.quote(target_url, safe="")
    return f"https://api.qrserver.com/v1/create-qr-code/?size={size}x{size}&margin=10&data={encoded}"

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_qr_png_bytes(target_url, size=600):
    try:
        qr_api = build_qr_image_url(target_url, size=size)
        resp = requests.get(qr_api, timeout=8)
        if resp.status_code == 200:
            return resp.content
    except Exception:
        pass
    return None

def render_local_invite_kit(league_name, invite_code):
    """Displays direct invite link, QR code, PNG download button, and WhatsApp share."""
    invite_url = build_local_invite_link(league_name, invite_code)
    qr_url = build_qr_image_url(invite_url, size=240)
    invite_msg = (
        f"🥊 You're invited to my Boxing Fight Night Predictor: {league_name}!\n"
        f"👉 Tap the link to create your nickname & pick your winners (100% Free):\n"
        f"{invite_url}"
    )
    wa_url = f"https://whatsapp.com{urllib.parse.quote(invite_msg)}"

    q_col1, q_col2 = st.columns([1, 2.2])
    with q_col1:
        st.image(qr_url, caption=f"Scan to join {league_name}", width=210)
        png_bytes = fetch_qr_png_bytes(invite_url, size=600)
        if png_bytes:
            st.download_button(
                label="📥 Download QR (.png)",
                data=png_bytes,
                file_name=f"{league_name.lower()}-boxing-qr.png",
                mime="image/png",
                use_container_width=True
            )
    with q_col2:
        st.markdown(f"**One-Tap Direct Invite Link** (auto-connects to `{league_name}`):")
        st.code(invite_url, language="text")
        st.markdown("**Ready-to-Send Group Invite Message:**")
        st.code(invite_msg, language="text")
        st.link_button("📲 Share Invite Link on WhatsApp", wa_url, type="primary", use_container_width=True)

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

def format_fight_times(lock_iso):
    try:
        dt_utc = datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
        uk_str = dt_utc.astimezone(ZoneInfo("Europe/London")).strftime("%a %d %b, %H:%M UK")
        et_str = dt_utc.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M ET")
        pt_str = dt_utc.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%H:%M PT")
        return f"🕒 {uk_str} | {et_str} | {pt_str}"
    except Exception:
        return lock_iso.replace("T", " ")[:16] + " UTC"

def is_within_last_7_days(lock_iso):
    try:
        dt = datetime.fromisoformat(lock_iso.replace("Z", "+00:00"))
        return dt >= (datetime.now(timezone.utc) - timedelta(days=7))
    except Exception:
        return True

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

def build_share_slip_text(player, league, picks_list, fight_lookup, invite_code=""):
    header = f"🥊 {player}'s Fight Night Picks"
    if league != "GLOBAL":
        header += f" ({league})"
    lines = [header, ""]
    for p in picks_list:
        f = fight_lookup.get(p["fight_id"], {})
        bout = f"{f.get('fighter_a', 'Fighter A')} vs {f.get('fighter_b', 'Fighter B')}"
        m_txt = f" ({p['pick_method']})" if p.get("pick_method") not in [None, "Draw", "Winner", "Winner Only"] else ""
        rd_txt = f" Rd {p['pick_round']}" if p.get("pick_method") == "KO/TKO" and p.get("pick_round") else ""
        lines.append(f"• {bout}: {p['pick_winner']}{m_txt}{rd_txt}")
    lines.append("")
    if league != "GLOBAL" and invite_code:
        lines.append(f"Join & Play 100% Free 👉 {build_local_invite_link(league, invite_code)}")
    else:
        lines.append(f"Play 100% Free 👉 {APP_SHARE_URL}")
    return "\n".join(lines)

def render_affiliate_banner():
    if AFFILIATE_URL and AFFILIATE_TEXT:
        title = AFFILIATE_TITLE or "🔥 Fight Night Free Bet Offer (18+)"
        st.markdown(f"""
        <div class="promo-box">
            <strong>{title}</strong><br/>
            <span>{AFFILIATE_TEXT} — <a href="{AFFILIATE_URL}" target="_blank" rel="noopener noreferrer">Claim Offer &rarr;</a></span><br/>
            <small style="color:#9ca3af;">18+ | T&Cs Apply | GambleAware.org</small>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# 4. DATA FETCHERS & CONFIRMATION MODAL
# ==========================================
def get_fights():
    if not supabase:
        return []
    res = supabase.table("fights").select("*").order("lock_time", desc=False).execute()
    return res.data or []

def get_all_picks():
    if not supabase:
        return []
    res = supabase.table("picks").select("*").execute()
    return res.data or []

def get_leagues():
    if not supabase:
        return {}
    res = supabase.table("leagues").select("*").execute()
    return {row["league_name"].upper(): row for row in (res.data or [])}

@st.dialog("🥊 Fight Card Picks Locked In!")
def show_confirmation_modal(player, league, picks_list, fight_lookup, invite_code=""):
    label = "Main Pro Predictor" if league == "GLOBAL" else f"Local Predictor: {league}"
    st.success(f"Your predictions are saved for **{player}** ({label})!")
    st.write("Here is your official Fight Night slip:")

    for p in picks_list:
        method_txt = f"({p['pick_method']})" if p["pick_method"] != "Draw" else ""
        round_txt = f"Rd {p['pick_round']}" if p["pick_method"] == "KO/TKO" and p["pick_round"] else ""
        st.markdown(f"🥊 **{p['pick_winner']}** {method_txt} {round_txt}")

    share_msg = build_share_slip_text(player, league, picks_list, fight_lookup, invite_code)
    wa_url = f"https://api.whatsapp.com/send?text={urllib.parse.quote(share_msg)}"
    st.link_button("📲 Share Slip on WhatsApp", wa_url, use_container_width=True)

    render_affiliate_banner()

    st.caption("Click 'Edit My Picks' anytime before ringwalk if you change your mind.")
    if st.button("View My Locked-In Slip", type="primary", use_container_width=True):
        st.rerun()

# ==========================================
# 5. APP HEADER & NAVIGATION
# ==========================================
st.title("🥊 Free Boxing Fight Night Predictor")
st.write("**5 pts** Correct Winner • **+3 pts** Exact Method (KO/TKO or Decision) • **+5 pts** Exact KO Round • **15 pts** Draw!")

if not supabase:
    st.error("⚠️ Database not connected. Check 'SUPABASE_URL' and 'SUPABASE_KEY' in Streamlit Secrets.")

all_fights = get_fights()
all_picks = get_all_picks()
all_leagues = get_leagues()
fight_lookup = {f["id"]: f for f in all_fights}

is_admin_view = st.query_params.get("admin") == "true"

# Check for deep-linked Local Predictor invite (?league=NAME&code=BOX-XXXXXX)
qp_league = str(st.query_params.get("league", "")).strip().upper()
qp_code = str(st.query_params.get("code", "")).strip().upper()

# Check if the invite link matches a real Local Predictor in Supabase
invited_league_obj = None
if qp_league and qp_league != "GLOBAL" and qp_league in all_leagues:
    if qp_code and qp_code == all_leagues[qp_league]["invite_code"].upper():
        invited_league_obj = all_leagues[qp_league]

nav_options = ["🥊 Make Fight Picks", "📋 My Current Picks", "🏆 Leaderboard"]
if is_admin_view:
    nav_options.append("🔐 Promoter Admin")

if "next_page" in st.session_state:
    st.session_state["current_page"] = st.session_state.pop("next_page")

if "current_page" not in st.session_state or st.session_state["current_page"] not in nav_options:
    st.session_state["current_page"] = "🥊 Make Fight Picks"

selected_page = st.radio(
    "Navigation",
    nav_options,
    key="current_page",
    horizontal=True,
    label_visibility="collapsed"
)
st.divider()

# ==========================================
# 6. PAGE 1: MAKE FIGHT PICKS
# ==========================================
if selected_page == "🥊 Make Fight Picks":
    if not st.session_state.get("profile_confirmed"):

        # ---------------------------------------------------------
        # PATH A: DIRECT INVITE LINK / QR CODE LANDING (ZERO FRICTION)
        # ---------------------------------------------------------
        if invited_league_obj and not st.session_state.get("bypass_invite_landing"):
            host_name = invited_league_obj.get("creator_username", "the Host")
            st.markdown(f"""
            <div class="invite-hero">
                <h3 style="margin:0 0 6px 0; color:#4ade80;">🎟️ You've Been Invited to: {qp_league}</h3>
                <p style="margin:0; color:#e2e8f0;">Hosted by <strong>{host_name}</strong> • Verified Invite Code <code>{qp_code}</code> already applied!</p>
            </div>
            """, unsafe_allow_html=True)

            st.subheader("Create Your Player Account to Unlock the Fight Card")
            with st.form("direct_invite_signup_form"):
                d_col1, d_col2, d_col3 = st.columns([1.6, 1.4, 1.5])
                in_user = d_col1.text_input(
                    "Choose Your Nickname",
                    value=st.session_state.get("active_user", ""),
                    placeholder="e.g. RingKing99"
                ).strip()
                in_pw = d_col2.text_input(
                    "Create Personal Password (6+ chars)",
                    value=st.session_state.get("active_pw", ""),
                    type="password",
                    placeholder="Protects your picks"
                ).strip()
                in_rec = d_col3.text_input(
                    "Recovery Word (Optional)",
                    value=st.session_state.get("active_rec", ""),
                    placeholder="e.g. favourite boxer"
                ).strip()

                direct_submitted = st.form_submit_button(
                    f"🥊 Enter {qp_league} & Make My Picks",
                    type="primary",
                    use_container_width=True
                )

            if direct_submitted:
                existing_rows = [p for p in all_picks if p["username"].lower() == in_user.lower()]
                saved_pw = existing_rows[0].get("pin") if existing_rows else None
                canonical_user = existing_rows[0]["username"] if existing_rows else in_user

                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif saved_pw and not check_pw(in_pw, saved_pw):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter your matching **Personal Password** to sign in, or pick a different nickname.")
                else:
                    if existing_rows and in_rec and supabase:
                        new_packed = pack_pin_and_recovery(in_pw, in_rec)
                        supabase.table("picks").update({"pin": new_packed}).eq("username", canonical_user).execute()
                    st.session_state["active_user"] = canonical_user
                    st.session_state["active_pw"] = in_pw
                    st.session_state["active_rec"] = in_rec
                    st.session_state["active_league"] = qp_league
                    st.session_state["active_invite"] = invited_league_obj["invite_code"]
                    st.session_state["profile_confirmed"] = True
                    st.rerun()

            if st.button("← Switch to Main Pro Predictor or Create Your Own League"):
                st.session_state["bypass_invite_landing"] = True
                st.rerun()

        # ---------------------------------------------------------
        # PATH B: STANDARD 3-MODE ENTRY GATE
        # ---------------------------------------------------------
        else:
            st.subheader("Step 1: Choose Which Predictor You Want to Play")

            mode_options = [
                "🌍 Main Pro Fight Predictor (Open to Everyone)",
                "🏠 Join a Local Predictor (Have a Name & Password)",
                "➕ Create Your Own Local Predictor (Pick Pro Fights or Make Your Own Card)"
            ]
            default_mode_idx = 1 if (qp_league and qp_league != "GLOBAL") else 0

            if qp_league and qp_league != "GLOBAL" and not invited_league_obj:
                st.warning(f"⚠️ The invite link for **{qp_league}** was invalid or expired. Double-check the name and `BOX-...` code below.")

            mode = st.radio(
                "Select Mode:",
                mode_options,
                index=default_mode_idx
            )

            with st.form("confirm_player_form"):
                st.markdown("#### Your Player Details")
                p_col1, p_col2, p_col3 = st.columns([1.6, 1.4, 1.5])
                in_user = p_col1.text_input(
                    "Your Player Nickname",
                    value=st.session_state.get("active_user", ""),
                    placeholder="e.g. RingKing99"
                ).strip()
                in_pw = p_col2.text_input(
                    "Personal Password (6+ chars)",
                    value=st.session_state.get("active_pw", ""),
                    type="password",
                    placeholder="Protects your nickname"
                ).strip()
                in_rec = p_col3.text_input(
                    "Recovery Word (Optional)",
                    value=st.session_state.get("active_rec", ""),
                    placeholder="e.g. favourite boxer / pet"
                ).strip()

                in_league = "GLOBAL"
                in_invite = ""

                if mode.startswith("🏠"):
                    st.markdown("#### Local Predictor Details")
                    l_col1, l_col2 = st.columns(2)
                    in_league = l_col1.text_input(
                        "Local Predictor Name",
                        value=qp_league if qp_league != "GLOBAL" else "",
                        placeholder="e.g. ESSEXBOXING"
                    ).strip().upper()
                    in_invite = l_col2.text_input(
                        "Unique Invite Password (Given by Creator)",
                        value=qp_code,
                        placeholder="e.g. BOX-A1B2C3"
                    ).strip().upper()
                elif mode.startswith("➕"):
                    st.markdown("#### Name Your New Local Predictor")
                    in_league = st.text_input(
                        "Choose a Unique Name for Your Local Predictor",
                        placeholder="e.g. REDLIONPUB or YORKHALL"
                    ).strip().upper()
                    st.caption("💡 Next, you'll get a QR Code + Direct Invite Link to share AND be able to choose Pro Fights or add your own custom bouts!")

                submitted = st.form_submit_button("✅ Confirm & Continue", type="primary", use_container_width=True)

            if submitted:
                existing_rows = [p for p in all_picks if p["username"].lower() == in_user.lower()]
                saved_pw = existing_rows[0].get("pin") if existing_rows else None
                canonical_user = existing_rows[0]["username"] if existing_rows else in_user

                if not is_clean_name(in_user):
                    st.error("⚠️ Nickname must be 3–20 clean characters (letters, numbers, spaces, or underscores only).")
                elif len(in_pw) < 6:
                    st.error("⚠️ Your Personal Password must be at least **6 characters** long.")
                elif saved_pw and not check_pw(in_pw, saved_pw):
                    st.error(f"🔒 Nickname **{canonical_user}** is already taken! Enter the matching **Personal Password** to unlock it (or use **Forgot Nickname / Password?** below).")
                elif mode.startswith("🏠"):
                    league_info = all_leagues.get(in_league)
                    if not in_league or not league_info:
                        st.error(f"⚠️ Local Predictor **{in_league}** was not found. Check the spelling with the person who created it!")
                    elif in_invite != league_info["invite_code"].upper():
                        st.error(f"🔒 Incorrect Invite Password for **{in_league}**! Ask the creator for the exact 'BOX-...' code.")
                    else:
                        if existing_rows and in_rec and supabase:
                            new_packed = pack_pin_and_recovery(in_pw, in_rec)
                            supabase.table("picks").update({"pin": new_packed}).eq("username", canonical_user).execute()
                        st.session_state["active_user"] = canonical_user
                        st.session_state["active_pw"] = in_pw
                        st.session_state["active_rec"] = in_rec
                        st.session_state["active_league"] = in_league
                        st.session_state["active_invite"] = league_info["invite_code"]
                        st.session_state["profile_confirmed"] = True
                        st.rerun()
                elif mode.startswith("➕"):
                    if not is_clean_name(in_league) or in_league == "GLOBAL":
                        st.error("⚠️ Local Predictor Name must be 3–20 clean characters (and cannot be 'GLOBAL').")
                    elif in_league in all_leagues:
                        st.error(f"⚠️ The name **{in_league}** is already taken! Choose another name, or select **Join a Local Predictor** above.")
                    elif supabase:
                        new_code = generate_invite_code()
                        supabase.table("leagues").insert({
                            "league_name": in_league,
                            "invite_code": new_code,
                            "creator_username": canonical_user,
                            "selected_fights": ""
                        }).execute()
                        if existing_rows and in_rec:
                            new_packed = pack_pin_and_recovery(in_pw, in_rec)
                            supabase.table("picks").update({"pin": new_packed}).eq("username", canonical_user).execute()
                        st.session_state["active_user"] = canonical_user
                        st.session_state["active_pw"] = in_pw
                        st.session_state["active_rec"] = in_rec
                        st.session_state["active_league"] = in_league
                        st.session_state["active_invite"] = new_code
                        st.session_state["just_created_league"] = True
                        st.session_state["profile_confirmed"] = True
                        st.session_state["next_page"] = "📋 My Current Picks"
                        st.rerun()
                else:
                    if existing_rows and in_rec and supabase:
                        new_packed = pack_pin_and_recovery(in_pw, in_rec)
                        supabase.table("picks").update({"pin": new_packed}).eq("username", canonical_user).execute()
                    st.session_state["active_user"] = canonical_user
                    st.session_state["active_pw"] = in_pw
                    st.session_state["active_rec"] = in_rec
                    st.session_state["active_league"] = "GLOBAL"
                    st.session_state["active_invite"] = ""
                    st.session_state["profile_confirmed"] = True
                    st.rerun()

        # SELF-SERVICE FORGOT USERNAME / PASSWORD EXPANDER (Available on both paths)
        with st.expander("🔑 Forgot Nickname or Password?", expanded=False):
            tab_find, tab_reset = st.tabs(["🔍 Find My Nickname", "🔄 Reset My Password"])

            with tab_find:
                search_q = st.text_input("Type part of your nickname (min 2 letters):", key="find_user_q").strip()
                if len(search_q) >= 2:
                    all_names = sorted({p["username"] for p in all_picks})
                    matches = [n for n in all_names if search_q.lower() in n.lower()]
                    if matches:
                        st.success("Matching player nicknames found: " + ", ".join(f"**{m}**" for m in matches[:15]))
                    else:
                        st.info("No matching nicknames found yet.")

            with tab_reset:
                st.caption("Reset your password using either your **Recovery Word** (set at signup) OR your **Local Predictor Invite Code (`BOX-...`)**.")
                with st.form("self_reset_pw_form"):
                    r_col1, r_col2 = st.columns(2)
                    rst_user = r_col1.text_input("Your Exact Nickname").strip()
                    rst_proof = r_col2.text_input("Recovery Word OR Invite Code (BOX-...)").strip()
                    r_col3, r_col4 = st.columns(2)
                    rst_new_pw = r_col3.text_input("New Personal Password (6+ chars)", type="password").strip()
                    rst_new_rec = r_col4.text_input("New Recovery Word (Optional)", placeholder="Leave blank to keep current").strip()
                    rst_btn = st.form_submit_button("Reset Password Now", type="primary")

                if rst_btn:
                    user_rows = [p for p in all_picks if p["username"].lower() == rst_user.lower()]
                    if not rst_user or not user_rows:
                        st.error("⚠️ Nickname not found. Check spelling in the 'Find My Nickname' tab.")
                    elif len(rst_new_pw) < 6:
                        st.error("⚠️ New Personal Password must be at least **6 characters** long.")
                    else:
                        exact_name = user_rows[0]["username"]
                        stored_pin = user_rows[0].get("pin", "")
                        user_league_pins = {(p.get("league_pin") or "").upper() for p in user_rows if p.get("league_pin")}
                        created_codes = {
                            lg["invite_code"].upper()
                            for lg in all_leagues.values()
                            if (lg.get("creator_username") or "").lower() == exact_name.lower()
                        }
                        valid_codes = user_league_pins.union(created_codes)

                        verified = check_recovery_word(rst_proof, stored_pin) or (rst_proof.upper() in valid_codes and rst_proof != "")

                        if not verified:
                            st.error("🔒 Recovery Word or Invite Code did not match this nickname. If you didn't set a Recovery Word, contact the site admin to reset it.")
                        elif supabase:
                            if rst_new_rec:
                                updated_pin = pack_pin_and_recovery(rst_new_pw, rst_new_rec)
                            else:
                                _, old_rec_hash = unpack_pin_and_recovery(stored_pin)
                                updated_pin = f"{hash_pw(rst_new_pw)}|{old_rec_hash}" if old_rec_hash else hash_pw(rst_new_pw)

                            supabase.table("picks").update({"pin": updated_pin}).eq("username", exact_name).execute()
                            st.success(f"✅ Password updated for **{exact_name}**! You can now log in above with your new password.")

    else:
        username = st.session_state["active_user"]
        user_pw_packed = pack_pin_and_recovery(
            st.session_state["active_pw"],
            st.session_state.get("active_rec", "")
        )
        existing_user_rows = [p for p in all_picks if p["username"].lower() == username.lower()]
        if existing_user_rows and not st.session_state.get("active_rec"):
            _, existing_rec_hash = unpack_pin_and_recovery(existing_user_rows[0].get("pin", ""))
            if existing_rec_hash:
                user_pw_packed = f"{hash_pw(st.session_state['active_pw'])}|{existing_rec_hash}"

        league_code = st.session_state["active_league"]
        invite_code = st.session_state.get("active_invite", "")
        league_info = all_leagues.get(league_code, {})

        bar_l, bar_r = st.columns([3.5, 1])
        if league_code == "GLOBAL":
            bar_l.info(f"🌍 Playing: **Main Pro Fight Predictor** | Player: **{username}**")
        else:
            bar_l.success(f"🏠 Playing Local Predictor: **{league_code}** (Invite Password: `{invite_code}`) | Player: **{username}**")

        if bar_r.button("🔄 Switch Predictor / Player", use_container_width=True):
            st.session_state["profile_confirmed"] = False
            st.rerun()

        if league_code != "GLOBAL" and invite_code:
            with st.expander(f"📲 Invite Friends to {league_code} (QR Code & Auto-Join Link)", expanded=False):
                render_local_invite_kit(league_code, invite_code)

        if league_code == "GLOBAL":
            pro_fights = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL"]
            open_pro = [f for f in pro_fights if f["status"] == "OPEN" and not is_locked(f["lock_time"])]
            recent_finished = [f for f in pro_fights if f["status"] == "FINISHED" and is_within_last_7_days(f["lock_time"])]

            if open_pro:
                first_dt = datetime.fromisoformat(open_pro[0]["lock_time"].replace("Z", "+00:00"))
                cutoff_dt = first_dt + timedelta(days=4)
                next_card = [
                    f for f in open_pro
                    if datetime.fromisoformat(f["lock_time"].replace("Z", "+00:00")) <= cutoff_dt
                ]
                visible_fights = recent_finished + next_card
            else:
                visible_fights = recent_finished
        else:
            chosen_pro_ids = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]
            visible_fights = [
                f for f in all_fights
                if (f.get("league_scope") or "").upper() == league_code or f["id"] in chosen_pro_ids
            ]

        if not visible_fights:
            if league_code != "GLOBAL":
                st.info(f"No fights added to **{league_code}** yet! Use **Build Your Fight Card** to select Pro Fights or add your own custom bouts.")
                if st.button("➕ Build My Fight Card Now", type="primary"):
                    st.session_state["next_page"] = "📋 My Current Picks"
                    st.rerun()
            else:
                st.info("No fights on the current card — the next fight card automatically unlocks here as soon as bouts are scheduled!")
        else:
            user_picks = {p["fight_id"]: p for p in existing_user_rows}
            rows_to_save = []

            st.subheader("Step 2: Pick Your Winners")
            for f in visible_fights:
                with st.container(border=True):
                    ko_display = format_fight_times(f["lock_time"])
                    st.caption(f"🏟️ {f['event_name']} • Ringwalk: **{ko_display}**")
                    st.subheader(f"🔴 {f['fighter_a']}  vs  🔵 {f['fighter_b']}")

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
                            m_res = f"by {act_m}" if act_m in ["KO/TKO", "Decision"] else ""
                            r_res = f"Rd {f['actual_round']}" if act_m == "KO/TKO" and f.get("actual_round") else ""
                            st.success(f"Official Result: **{f['actual_winner']} {m_res} {r_res}** | You scored **+{pts} pts**")
                        else:
                            st.warning("🔒 Ringwalk reached — picks locked!")
                    else:
                        col_w, col_m, col_r = st.columns([2, 2, 1])
                        winner_opts = [f["fighter_a"], f["fighter_b"], "Draw"]
                        def_w = winner_opts.index(existing["pick_winner"]) if existing.get("pick_winner") in winner_opts else 0
                        pick_w = col_w.selectbox("Who Wins?", winner_opts, index=def_w, key=f"w_{f['id']}")

                        method_opts = ["KO/TKO", "Decision"]
                        def_m = method_opts.index(existing["pick_method"]) if existing.get("pick_method") in method_opts else 0
                        pick_m = col_m.selectbox(
                            "Exact Method (+3 pts)",
                            method_opts,
                            index=def_m,
                            key=f"m_{f['id']}",
                            disabled=(pick_w == "Draw")
                        )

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
                            "pin": user_pw_packed,
                            "league_code": league_code,
                            "league_pin": invite_code,
                            "fight_id": f["id"],
                            "pick_winner": pick_w,
                            "pick_method": pick_m,
                            "pick_round": pick_r
                        })

            if rows_to_save and st.button("🔒 Lock In My Fight Card Picks", type="primary", use_container_width=True):
                if supabase:
                    supabase.table("picks").upsert(rows_to_save, on_conflict="username,fight_id").execute()
                    st.session_state["confirm_popup"] = {
                        "player": username,
                        "league": league_code,
                        "invite": invite_code,
                        "picks": rows_to_save
                    }
                    st.session_state["next_page"] = "📋 My Current Picks"
                    st.rerun()

            render_affiliate_banner()

            if league_code == "GLOBAL":
                st.info("ℹ️ **Next Fight Cards:** Only the upcoming fight card is shown above — the next fight card automatically unlocks here as soon as this one finishes!")

    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(
            popup_data["player"],
            popup_data["league"],
            popup_data["picks"],
            fight_lookup,
            popup_data.get("invite", "")
        )

# ==========================================
# 7. PAGE 2: MY CURRENT PICKS & HOST TOOLS
# ==========================================
elif selected_page == "📋 My Current Picks":
    if "confirm_popup" in st.session_state:
        popup_data = st.session_state.pop("confirm_popup")
        show_confirmation_modal(
            popup_data["player"],
            popup_data["league"],
            popup_data["picks"],
            fight_lookup,
            popup_data.get("invite", "")
        )

    mc1, mc2 = st.columns([2, 1.3])
    check_user = mc1.text_input("Player Nickname", value=st.session_state.get("active_user", ""), key="check_user_box").strip()
    check_pw_in = mc2.text_input("Your Personal Password", value=st.session_state.get("active_pw", ""), type="password", key="check_pw_box").strip()

    if not check_user:
        st.info("👆 Enter your nickname and personal password above to view your slip or manage your local predictor.")
    else:
        my_rows = [p for p in all_picks if p["username"].lower() == check_user.lower()]
        stored_pw = my_rows[0].get("pin") if my_rows else hash_pw(st.session_state.get("active_pw", ""))

        if my_rows and not check_pw(check_pw_in, stored_pw):
            st.warning(f"🔒 Enter the correct **Personal Password** for **{check_user}** to view or edit your picks (or reset it on the **Make Fight Picks** tab).")
        elif not my_rows and not st.session_state.get("profile_confirmed"):
            st.info(f"No picks found yet for **{check_user}**.")
            if st.button("🥊 Go Make Your Picks", type="primary"):
                st.session_state["next_page"] = "🥊 Make Fight Picks"
                st.rerun()
        else:
            active_lg = st.session_state.get("active_league") or (my_rows[0].get("league_code", "GLOBAL") if my_rows else "GLOBAL")
            league_info = all_leagues.get(active_lg, {})
            inv = league_info.get("invite_code", "")

            st.session_state["active_user"] = check_user
            st.session_state["active_pw"] = check_pw_in
            st.session_state["active_league"] = active_lg
            st.session_state["profile_confirmed"] = True

            # NEW LEAGUE CREATED CELEBRATION + QR CODE & DIRECT SHARE LINK
            if st.session_state.pop("just_created_league", False) and active_lg != "GLOBAL":
                st.success(f"🎉 Your Local Predictor **{active_lg}** is live! Share this QR code or auto-join link so friends only need to create their nickname & password:")
                render_local_invite_kit(active_lg, inv)
                st.divider()

            # OPTIONAL RECOVERY WORD SETUP / UPDATE BOX
            if my_rows and supabase:
                rec_configured = has_recovery_set(stored_pw)
                exp_label = "🛡️ Security & Recovery Word (Configured ✅)" if rec_configured else "⚠️ Set a Recovery Word (Recommended in case you forget your password)"
                with st.expander(exp_label, expanded=False):
                    with st.form("update_rec_word_form"):
                        new_rec_val = st.text_input(
                            "Memorable Recovery Word / Clue",
                            placeholder="e.g. name of your first gym or favourite fighter"
                        ).strip()
                        if st.form_submit_button("Save Recovery Word"):
                            if len(new_rec_val) < 2:
                                st.error("Please enter at least 2 characters.")
                            else:
                                updated = pack_pin_and_recovery(check_pw_in, new_rec_val)
                                supabase.table("picks").update({"pin": updated}).eq("username", my_rows[0]["username"]).execute()
                                st.session_state["active_rec"] = new_rec_val
                                st.success("✅ Recovery Word saved! You can use it anytime to reset your password.")
                                st.rerun()

            # HOST TOOLS FOR LOCAL PREDICTOR CREATORS
            if active_lg != "GLOBAL" and league_info.get("creator_username", "").lower() == check_user.lower() and supabase:
                st.subheader(f"🛠️ Build & Manage Your Local Predictor ({active_lg})")
                st.write(f"Share Name **`{active_lg}`** + Invite Password **`{inv}`** — or use your QR Code & Auto-Join Link below:")

                with st.expander(f"📲 QR Code & Auto-Join Invite Link for {active_lg}", expanded=True):
                    render_local_invite_kit(active_lg, inv)

                build_choice = st.radio(
                    "How do you want to build your fight card?",
                    ["🌍 Choose from Upcoming Pro Fights (Auto-Graded)", "✍️ Create Your Own Custom / Local Bouts"],
                    horizontal=True
                )

                if build_choice.startswith("🌍"):
                    pro_open = [f for f in all_fights if (f.get("league_scope") or "GLOBAL").upper() == "GLOBAL" and f["status"] == "OPEN"]
                    current_selected = [x.strip() for x in (league_info.get("selected_fights") or "").split(",") if x.strip()]

                    if not pro_open:
                        st.info("No pro fights available to select right now.")
                    else:
                        with st.form("select_pro_fights_form"):
                            st.write("Tick the Pro Fights you want included in your Local Predictor:")
                            new_selected = []
                            for pf in pro_open:
                                ko_txt = format_fight_times(pf["lock_time"])
                                label = f"**{pf['fighter_a']} vs {pf['fighter_b']}** ({ko_txt})"
                                if st.checkbox(label, value=(pf["id"] in current_selected), key=f"chk_{pf['id']}"):
                                    new_selected.append(pf["id"])

                            if st.form_submit_button("✅ Save Selected Pro Fights to My Card", type="primary"):
                                supabase.table("leagues").update({
                                    "selected_fights": ",".join(new_selected)
                                }).eq("league_name", active_lg).execute()
                                st.success(f"Saved {len(new_selected)} pro fights to **{active_lg}**! Click **Make Fight Picks** to enter your predictions.")
                                st.rerun()
                else:
                    with st.form("private_league_add_fight"):
                        ev_name = st.text_input("Event / Show Name", placeholder="e.g. Friday Night Club Show")
                        fc1, fc2 = st.columns(2)
                        fa = fc1.text_input("Fighter A (Red Corner)", placeholder="e.g. Billy Smith")
                        fb = fc2.text_input("Fighter B (Blue Corner)", placeholder="e.g. Tommy Jones")
                        fd1, fd2 = st.columns(2)
                        f_date = fd1.date_input("Fight Date")
                        f_time = fd2.time_input("Ringwalk Lock Time (UK Time)")

                        if st.form_submit_button("➕ Add Custom Bout to My Card", type="primary"):
                            if not (is_clean_text(ev_name) and is_clean_text(fa) and is_clean_text(fb)):
                                st.error("⚠️ Please enter clean, valid names (2–40 characters, no profanity).")
                            else:
                                local_dt = datetime.combine(f_date, f_time).replace(tzinfo=ZoneInfo("Europe/London"))
                                lock_iso = local_dt.astimezone(timezone.utc).isoformat()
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
                                st.success(f"Added **{fa} vs {fb}** to **{active_lg}**!")
                                st.rerun()

                local_open = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg and f["status"] != "FINISHED"]
                if local_open:
                    with st.expander("🏆 Grade Finished Custom Bout", expanded=True):
                        sel_local = st.selectbox("Select Custom Bout", [f"{f['fighter_a']} vs {f['fighter_b']} ({f['id'][-8:]})" for f in local_open])
                        t_suffix = sel_local.split("(")[-1].replace(")", "")
                        t_fight = next(f for f in local_open if f["id"].endswith(t_suffix))

                        lc1, lc2, lc3 = st.columns([2, 2, 1])
                        lw = lc1.selectbox("Official Winner", [t_fight["fighter_a"], t_fight["fighter_b"], "Draw"], key="loc_w")
                        lm = lc2.selectbox("Method", ["KO/TKO", "Decision", "Draw"], key="loc_m")
                        lr = lc3.number_input("Round", min_value=1, max_value=12, value=3, key="loc_r")

                        if st.button("Publish Custom Result", key="pub_local_btn"):
                            supabase.table("fights").update({
                                "status": "FINISHED",
                                "actual_winner": lw,
                                "actual_method": lm,
                                "actual_round": lr if lm == "KO/TKO" else None
                            }).eq("id", t_fight["id"]).execute()
                            st.success("Bout graded and leaderboard updated!")
                            st.rerun()

                local_all = [f for f in all_fights if (f.get("league_scope") or "").upper() == active_lg]
                if local_all:
                    with st.expander("🗑️ Delete a Custom Bout", expanded=False):
                        del_label = st.selectbox(
                            "Select Bout to Remove",
                            [f"{f['fighter_a']} vs {f['fighter_b']} [{f['status']}] ({f['id'][-8:]})" for f in local_all],
                            key="del_local_sel"
                        )
                        del_suffix = del_label.split("(")[-1].replace(")", "")
                        del_fight = next(f for f in local_all if f["id"].endswith(del_suffix))

                        if st.button("Delete Selected Bout", key="del_local_btn"):
                            supabase.table("picks").delete().eq("fight_id", del_fight["id"]).execute()
                            supabase.table("fights").delete().eq("id", del_fight["id"]).execute()
                            st.success(f"Deleted **{del_fight['fighter_a']} vs {del_fight['fighter_b']}**!")
                            st.rerun()

                st.divider()

            # LOCKED-IN PICKS DISPLAY
            st.subheader("📋 My Current Locked-In Picks")
            top_l, top_r = st.columns([3, 1.2])

            if active_lg == "GLOBAL":
                top_l.info(f"🌍 **Main Pro Fight Predictor** — Active Slip for **{check_user}**")
            else:
                top_l.success(f"🏠 Local Predictor: **{active_lg}** | Invite Password: **`{inv}`**")

            if top_r.button("✏️ Go to Fight Card / Edit Picks", type="primary", use_container_width=True):
                st.session_state["next_page"] = "🥊 Make Fight Picks"
                st.rerun()

            if active_lg != "GLOBAL" and inv and league_info.get("creator_username", "").lower() != check_user.lower():
                with st.expander(f"📲 Share {active_lg} QR Code & Invite Link", expanded=False):
                    render_local_invite_kit(active_lg, inv)

            if not my_rows:
                st.info("You haven't locked in picks yet — build your card above (if hosting) and click **Go to Fight Card**!")
            else:
                with st.expander("📲 Share My Fight Night Picks (WhatsApp / Copy Text)", expanded=False):
                    share_txt = build_share_slip_text(check_user, active_lg, my_rows, fight_lookup, inv)
                    st.code(share_txt, language="text")
                    wa_link = f"https://api.whatsapp.com/send?text={urllib.parse.quote(share_txt)}"
                    st.link_button("📲 Send via WhatsApp", wa_link)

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

# ==========================================
# 8. PAGE 3: LEADERBOARD
# ==========================================
elif selected_page == "🏆 Leaderboard":
    st.subheader("Fight Night & Season Standings")
    col_m1, col_m2 = st.columns(2)

    board_mode = col_m1.radio(
        "Which Predictor?",
        ["🌍 Main Pro Fight Predictor", "🏠 A Local Predictor"],
        horizontal=True
    )
    timeframe = col_m2.radio(
        "Timeframe:",
        ["📅 This Weekend's Fight Night (Last 7 Days)", "🏆 All-Time Season Standings"],
        horizontal=True
    )

    filter_lg = "GLOBAL"
    if board_mode.startswith("🏠"):
        default_lg = st.session_state.get("active_league", "")
        if default_lg == "GLOBAL":
            default_lg = qp_league if qp_league != "GLOBAL" else ""
        filter_lg = st.text_input(
            "Enter Local Predictor Name:",
            value=default_lg,
            placeholder="e.g. REDLIONPUB"
        ).strip().upper()

    board = {}
    for p in all_picks:
        p_lg = p.get("league_code", "GLOBAL").upper()
        if board_mode.startswith("🌍") and p_lg != "GLOBAL":
            continue
        if board_mode.startswith("🏠") and (not filter_lg or p_lg != filter_lg):
            continue

        user = p["username"]
        if user not in board:
            board[user] = {"Player": user, "Exact Calls": 0, "Total Points": 0}

        f = fight_lookup.get(p["fight_id"])
        if f and f["status"] == "FINISHED":
            if timeframe.startswith("📅") and not is_within_last_7_days(f["lock_time"]):
                continue
            pts, is_exact = calculate_fight_points(p, f)
            board[user]["Total Points"] += pts
            if is_exact:
                board[user]["Exact Calls"] += 1

    if board:
        df = pd.DataFrame(list(board.values())).sort_values(
            by=["Total Points", "Exact Calls"],
            ascending=False
        ).reset_index(drop=True)
        ranks = ["👑 #1 Winner" if i == 0 and df.loc[i, "Total Points"] > 0 else f"#{i + 1}" for i in range(len(df))]
        df.insert(0, "Rank", ranks)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        if board_mode.startswith("🏠") and not filter_lg:
            st.info("👆 Type a Local Predictor Name above to see its standings.")
        else:
            st.info("No scored picks yet for this timeframe — results appear automatically as soon as fights finish!")

# ==========================================
# 9. PAGE 4: HIDDEN PROMOTER ADMIN PANEL
# ==========================================
elif selected_page == "🔐 Promoter Admin":
    st.subheader("Master Admin Control & Full Site Overview")
    pwd = st.text_input("Admin Password", type="password")

    if pwd == ADMIN_PASSWORD and supabase:
        unique_players = len({p["username"] for p in all_picks})
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Fights", len(all_fights))
        m2.metric("Local Predictors", len(all_leagues))
        m3.metric("Active Players", unique_players)
        m4.metric("Total Picks Made", len(all_picks))

        st.divider()

        with st.expander("🔄 Reset Leaderboard (Start a New Season)", expanded=False):
            st.warning("⚠️ This will clear all player picks and reset everyone's points back to 0.")
            confirm_reset = st.checkbox("Yes, I want to clear the leaderboard and reset all points to 0", key="confirm_lb_reset")
            if st.button("Reset Leaderboard Now", type="primary", disabled=not confirm_reset):
                supabase.table("picks").delete().neq("username", "").execute()
                st.success("Leaderboard reset! All player points are back to 0.")
                st.rerun()

        with st.expander("🏆 1. Grade Fight / Add Exact Method & Round Bonus", expanded=False):
            st.caption("Pro winners are graded automatically every 6 hours. Use this to award +3 Method and +5 Round bonus points.")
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

        with st.expander(f"🥊 2. All Fights Created ({len(all_fights)})", expanded=True):
            if all_fights:
                df_fights = pd.DataFrame(all_fights)[["event_name", "fighter_a", "fighter_b", "league_scope", "status", "lock_time", "actual_winner", "actual_method", "actual_round"]]
                st.dataframe(df_fights, use_container_width=True, hide_index=True)

                del_f_label = st.selectbox("Select Any Fight to Delete", [f"{f['fighter_a']} vs {f['fighter_b']} [{f.get('league_scope', 'GLOBAL')}] ({f['id'][:8]})" for f in all_fights], key="adm_del_f")
                del_f_id = del_f_label.split("(")[-1].replace(")", "")
                target_del_f = next(f for f in all_fights if f["id"].startswith(del_f_id))

                if st.button("🗑️ Delete Selected Fight & Its Picks"):
                    supabase.table("picks").delete().eq("fight_id", target_del_f["id"]).execute()
                    supabase.table("fights").delete().eq("id", target_del_f["id"]).execute()
                    st.success("Fight deleted!")
                    st.rerun()
            else:
                st.info("No fights in database yet.")

        with st.expander(f"🏠 3. All Local Predictors Created ({len(all_leagues)})", expanded=True):
            if all_leagues:
                df_leagues = pd.DataFrame(list(all_leagues.values()))
                st.dataframe(df_leagues, use_container_width=True, hide_index=True)

                del_lg_name = st.selectbox("Select Local Predictor to Delete", sorted(list(all_leagues.keys())), key="adm_del_lg")
                if st.button("🗑️ Delete Local Predictor, Its Fights & Picks"):
                    supabase.table("picks").delete().eq("league_code", del_lg_name).execute()
                    supabase.table("fights").delete().eq("league_scope", del_lg_name).execute()
                    supabase.table("leagues").delete().eq("league_name", del_lg_name).execute()
                    st.success(f"Deleted Local Predictor {del_lg_name}!")
                    st.rerun()
            else:
                st.info("No Local Predictors created yet.")

        with st.expander(f"📋 4. All Player Picks Submitted ({len(all_picks)})", expanded=False):
            if all_picks:
                fight_names = {f["id"]: f"{f['fighter_a']} vs {f['fighter_b']}" for f in all_fights}
                clean_picks = []
                pick_options = []

                for idx, p in enumerate(all_picks):
                    b_name = fight_names.get(p["fight_id"], p["fight_id"])
                    clean_picks.append({
                        "Player": p["username"],
                        "Predictor": p.get("league_code", "GLOBAL"),
                        "Bout": b_name,
                        "Pick": p["pick_winner"],
                        "Method": p.get("pick_method", ""),
                        "Round": p.get("pick_round")
                    })
                    pick_options.append(f"#{idx + 1} | {p['username']} -> {b_name} ({p['pick_winner']})")

                st.dataframe(pd.DataFrame(clean_picks), use_container_width=True, hide_index=True)

                col_d1, col_d2 = st.columns(2)
                with col_d1:
                    sel_single = st.selectbox("Delete One Specific Pick", pick_options, key="del_one_pick")
                    if st.button("🗑️ Delete This Single Pick"):
                        pick_idx = int(sel_single.split("|")[0].replace("#", "").strip()) - 1
                        target_p = all_picks[pick_idx]
                        supabase.table("picks").delete().eq("username", target_p["username"]).eq("fight_id", target_p["fight_id"]).execute()
                        st.success("Single pick deleted!")
                        st.rerun()

                with col_d2:
                    all_users = sorted(list({p["username"] for p in all_picks}))
                    bad_user = st.selectbox("Wipe Entire Player (All Picks)", all_users, key="del_whole_user")
                    if st.button("🗑️ Delete All Picks for Selected Player"):
                        supabase.table("picks").delete().eq("username", bad_user).execute()
                        st.success(f"Removed {bad_user} from the leaderboard!")
                        st.rerun()
            else:
                st.info("No picks submitted yet.")

        with st.expander("🔑 5. Reset a Player's Personal Password (Admin Override)", expanded=False):
            all_users_rst = sorted(list({p["username"] for p in all_picks}))
            if all_users_rst:
                adm_rst_user = st.selectbox("Select Player", all_users_rst, key="adm_rst_user")
                adm_rst_pw = st.text_input("Set Temporary Password (6+ chars)", key="adm_rst_pw").strip()
                if st.button("Update Player Password", key="adm_rst_btn"):
                    if len(adm_rst_pw) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        supabase.table("picks").update({"pin": hash_pw(adm_rst_pw)}).eq("username", adm_rst_user).execute()
                        st.success(f"Password reset for **{adm_rst_user}**!")
                        st.rerun()
            else:
                st.info("No players in database yet.")

st.divider()
st.caption("100% Free to Play • Entertainment purposes only. 18+ | GambleAware.org")
