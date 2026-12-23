import os
import re
import random
import string
import hashlib
import smtplib
from email.mime.text import MIMEText
import streamlit as st
from supabase import create_client, Client

SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", ""))
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", ""))
NOTIFY_EMAIL = st.secrets.get("NOTIFY_EMAIL", os.environ.get("NOTIFY_EMAIL", "freeboxingfightnightpredictor@gmail.com"))
GMAIL_APP_PASSWORD = st.secrets.get("GMAIL_APP_PASSWORD", os.environ.get("GMAIL_APP_PASSWORD", ""))
SMTP_HOST = "smtp." + "gmail." + "com"

BLOCKED_TERMS = set(
    t.strip().lower()
    for t in st.secrets.get("BLOCKED_TERMS", os.environ.get("BLOCKED_TERMS", "admin,system,moderator")).split(",")
    if t.strip()
)

@st.cache_resource
def init_supabase() -> Client | None:
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            return create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception:
            return None
    return None

supabase = init_supabase()

@st.cache_data(ttl=30, show_spinner=False)
def load_data():
    if not supabase:
        return [], {}, []
    try:
        f_res = supabase.table("fights").select("*").order("lock_time").execute()
        l_res = supabase.table("leagues").select("*").execute()
        p_res = supabase.table("picks").select("*").execute()
        fights = f_res.data or []
        leagues = {row["league_name"].strip().upper(): row for row in (l_res.data or []) if row.get("league_name")}
        picks = p_res.data or []
        return fights, leagues, picks
    except Exception:
        return [], {}, []
def clear_db_cache():
    load_data.clear()

def send_admin_alert_email(subject, body_text):
    if not NOTIFY_EMAIL or not GMAIL_APP_PASSWORD:
        return False, "Missing NOTIFY_EMAIL or GMAIL_APP_PASSWORD."
    try:
        msg = MIMEText(body_text, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = NOTIFY_EMAIL
        msg["To"] = NOTIFY_EMAIL
        with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=8) as srv:
            srv.login(NOTIFY_EMAIL, GMAIL_APP_PASSWORD.replace(" ", ""))
            srv.send_message(msg)
        return True, "Sent!"
    except Exception as e:
        return False, str(e)

def hash_pw(raw_pw):
    return hashlib.sha256(f"box_salt_2026_{raw_pw.strip()}".encode("utf-8")).hexdigest()[:24]

def pack_pin_and_recovery(raw_pw, raw_rec=""):
    pw_h = hash_pw(raw_pw)
    rec_clean = raw_rec.strip().lower()
    if rec_clean:
        rec_h = hashlib.sha256(f"box_rec_2026_{rec_clean}".encode("utf-8")).hexdigest()[:16]
        return f"{pw_h}|{rec_h}"
    return pw_h

def unpack_pin_and_recovery(stored_val):
    s = str(stored_val or "").strip()
    if "|" in s:
        p1, p2 = s.split("|", 1)
        return p1, p2
    return s, ""

def check_pw(raw_pw, stored_val):
    if not stored_val:
        return True
    candidates = [c for c in (stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]) if str(c or "").strip()]
    if not candidates:
        return True
    clean_in = raw_pw.strip()
    h_cur = hash_pw(clean_in)
    h_full = hashlib.sha256(f"box_salt_2026_{clean_in}".encode("utf-8")).hexdigest()
    h_unsalted = hashlib.sha256(clean_in.encode("utf-8")).hexdigest()
    for item in candidates:
        saved_pw_h, _ = unpack_pin_and_recovery(item)
        if saved_pw_h and saved_pw_h in (h_cur, h_full, h_unsalted, h_unsalted[:24], clean_in):
            return True
    return False
def generate_invite_code():
    return "BOX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

def is_clean_name(val, min_len=3, max_len=20):
    s = (val or "").strip()
    if not (min_len <= len(s) <= max_len) or not re.match(r"^[A-Za-z0-9 _-]+$", s):
        return False
    low = re.sub(r"[^a-z]", "", s.lower())
    return not any(bw in low for bw in BLOCKED_TERMS)

def is_clean_text(val, max_len=140):
    s = (val or "").strip()
    if not s or len(s) > max_len:
        return False
    low = re.sub(r"[^a-z]", "", s.lower())
    return not any(bw in low for bw in BLOCKED_TERMS)

def find_existing_nickname(nickname, all_picks, all_leagues):
    target = (nickname or "").strip().lower()
    if not target:
        return None, None
    canonical = None
    pins = []
    for p in all_picks:
        u = (p.get("username") or "").strip()
        if u.lower() == target:
            canonical = canonical or u
            if p.get("pin") and p["pin"] not in pins:
                pins.append(p["pin"])
    for lg in all_leagues.values():
        if (lg.get("invite_code") or "") == "CHAT-WALL":
            continue
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            if ms.startswith("AUTH:"):
                parts = ms.split(":", 2)
                if len(parts) == 3 and parts[1].strip().lower() == target:
                    canonical = canonical or parts[1].strip()
                    if parts[2] and parts[2] not in pins:
                        pins.append(parts[2])
            elif ms and not ms.startswith("BANNED:") and ms.lower() == target:
                canonical = canonical or ms
    return (canonical, pins) if canonical else (None, None)
def record_league_member(league_code, username, all_leagues, packed_pw=""):
    if not supabase or not username:
        return
    if league_code == "GLOBAL":
        if packed_pw:
            try:
                cur_m = (all_leagues.get("GLOBAL", {}).get("members") or "").split(",")
                kept = [x.strip() for x in cur_m if x.strip() and not x.strip().lower().startswith(f"auth:{username.lower()}:")]
                kept.append(f"AUTH:{username}:{packed_pw}")
                if "GLOBAL" in all_leagues:
                    supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", "GLOBAL").execute()
                else:
                    supabase.table("leagues").insert({
                        "league_name": "GLOBAL", "invite_code": "GLOBAL", "creator_username": "SYSTEM",
                        "selected_fights": "", "prize_note": "", "members": ",".join(kept)
                    }).execute()
                clear_db_cache()
            except Exception:
                pass
        return
    lg = all_leagues.get(league_code)
    if not lg:
        return
    cur_m = [x.strip() for x in (lg.get("members") or "").split(",") if x.strip()]
    existing_auth = next((x for x in cur_m if x.lower().startswith(f"auth:{username.lower()}:")), "")
    kept = [x for x in cur_m if not (x.lower() == username.lower() or x.lower().startswith(f"auth:{username.lower()}:"))]
    if packed_pw:
        kept.append(f"AUTH:{username}:{packed_pw}")
    elif existing_auth:
        kept.append(existing_auth)
    else:
        kept.append(username)
    try:
        supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", league_code).execute()
        clear_db_cache()
    except Exception:
        pass
def get_user_local_leagues(username, all_picks, all_leagues):
    u_low = (username or "").strip().lower()
    if not u_low:
        return []
    found = set()
    for p in all_picks:
        if (p.get("username") or "").strip().lower() == u_low:
            lc = (p.get("league_code") or "GLOBAL").strip().upper()
            if lc and lc != "GLOBAL":
                found.add(lc)
    for lc, lg in all_leagues.items():
        if lc == "GLOBAL" or (lg.get("invite_code") or "") in ["REQ-PENDING", "CHAT-WALL"]:
            continue
        if (lg.get("creator_username") or "").strip().lower() == u_low:
            found.add(lc)
        for m in (lg.get("members") or "").split(","):
            ms = m.strip()
            n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
            if n_part.lower() == u_low:
                found.add(lc)
    return sorted(found)

def get_league_roster(league_code, all_leagues, all_picks):
    roster = {}
    lg = all_leagues.get(league_code, {})
    cr = (lg.get("creator_username") or "").strip()
    if cr and cr != "SYSTEM":
        roster[cr.lower()] = cr
    for m in (lg.get("members") or "").split(","):
        ms = m.strip()
        if not ms or ms.startswith("BANNED:"):
            continue
        n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
        if n_part:
            roster.setdefault(n_part.lower(), n_part)
    for p in all_picks:
        if (p.get("league_code") or "").strip().upper() == league_code:
            u = (p.get("username") or "").strip()
            if u:
                roster.setdefault(u.lower(), u)
    return sorted(roster.values(), key=lambda x: x.lower())

def has_recovery_set(stored_val):
    candidates = stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]
    return any(bool(unpack_pin_and_recovery(c)[1]) for c in candidates if c)

def check_recovery_word(raw_rec, stored_val):
    if not raw_rec.strip():
        return False
    candidates = stored_val if isinstance(stored_val, (list, set, tuple)) else [stored_val]
    cand_h = hashlib.sha256(f"box_rec_2026_{raw_rec.strip().lower()}".encode("utf-8")).hexdigest()[:16]
    for c in candidates:
        _, saved_rec_h = unpack_pin_and_recovery(c)
        if saved_rec_h and cand_h == saved_rec_h:
            return True
    return False

def update_user_credentials_everywhere(username, packed_pin, all_leagues):
    if not supabase or not username or not packed_pin:
        return
    u_clean = username.strip()
    u_low = u_clean.lower()
    try:
        supabase.table("picks").update({"pin": packed_pin}).ilike("username", u_clean).execute()
    except Exception:
        pass
    for lg_code, lg in all_leagues.items():
        if (lg.get("invite_code") or "") in ["REQ-PENDING", "CHAT-WALL"]:
            continue
        cur_m = [x.strip() for x in (lg.get("members") or "").split(",") if x.strip()]
        changed = False
        new_m = []
        for m in cur_m:
            if m.lower() == u_low or m.lower().startswith(f"auth:{u_low}:"):
                new_m.append(f"AUTH:{u_clean}:{packed_pin}")
                changed = True
            else:
                new_m.append(m)
        if changed:
            try:
                supabase.table("leagues").update({"members": ",".join(new_m)}).eq("league_name", lg_code).execute()
            except Exception:
                pass
    clear_db_cache()

def leave_local_league(league_code, username, all_leagues):
    if not supabase or not league_code or league_code == "GLOBAL":
        return
    lg = all_leagues.get(league_code)
    if not lg:
        return
    supabase.table("picks").delete().eq("league_code", league_code).ilike("username", username.strip()).execute()
    kept = []
    for m in (lg.get("members") or "").split(","):
        ms = m.strip()
        if not ms:
            continue
        n_part = ms.split(":", 2)[1].strip() if ms.startswith("AUTH:") and ":" in ms else ms
        if n_part.lower() != username.strip().lower():
            kept.append(ms)
    supabase.table("leagues").update({"members": ",".join(kept)}).eq("league_name", league_code).execute()
    clear_db_cache()
