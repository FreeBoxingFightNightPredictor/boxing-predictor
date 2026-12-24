import os
import re
import hashlib
import secrets
import smtplib
from email.message import EmailMessage
import streamlit as st
from supabase import create_client

SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", "")).strip().rstrip("/")
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", "")).strip()
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None

@st.cache_data(ttl=30, show_spinner=False)
def load_data():
    if not supabase:
        return [], {}, []
    try:
        f_rows = supabase.table("fights").select("*").execute().data or []
        l_rows = supabase.table("leagues").select("*").execute().data or []
        p_rows = supabase.table("picks").select("*").execute().data or []
        l_map = {(r.get("league_name") or "").strip().upper(): r for r in l_rows if r.get("league_name")}
        return f_rows, l_map, p_rows
    except Exception:
        return [], {}, []

def clear_db_cache():
    load_data.clear()

def send_admin_alert_email(subject, body, to_override="", pdf_bytes=None, pdf_filename="poster.pdf", extra_attachment=None):
    sender = str(st.secrets.get("NOTIFY_EMAIL", st.secrets.get("SMTP_USER", os.environ.get("NOTIFY_EMAIL", ""))) or "").strip()
    app_pw = str(st.secrets.get("GMAIL_APP_PASSWORD", st.secrets.get("SMTP_PASS", os.environ.get("GMAIL_APP_PASSWORD", ""))) or "").replace(" ", "").strip()
    recipient = (to_override or sender).strip()
    if not (sender and app_pw and recipient):
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"Final Bell Predictor <{sender}>"
        msg["To"] = recipient
        msg.set_content(body)
        if pdf_bytes:
            msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=pdf_filename)
        if extra_attachment and len(extra_attachment) == 3:
            att_bytes, att_mime, att_name = extra_attachment
            m_main, m_sub = (att_mime.split("/", 1) if "/" in str(att_mime) else ("application", "octet-stream"))
            msg.add_attachment(att_bytes, maintype=m_main, subtype=m_sub, filename=att_name)
        with smtplib.SMTP_SSL("smtp." + "gmail.com", 465, timeout=12) as srv:
            srv.login(sender, app_pw)
            srv.send_message(msg)
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False
def hash_pw(raw_pw):
    return hashlib.sha256(str(raw_pw or "").strip().encode("utf-8")).hexdigest()

def pack_pin_and_recovery(pin_raw, rec_raw=""):
    p_h = hash_pw(pin_raw)
    r_clean = str(rec_raw or "").strip().lower()
    return f"{p_h}|REC:{hash_pw(r_clean)}" if r_clean else p_h

def unpack_pin_and_recovery(stored_val):
    s = str(stored_val or "").strip()
    if "|REC:" in s:
        p_part, r_part = s.split("|REC:", 1)
        return p_part.strip(), r_part.strip()
    return s, ""

def check_pw(raw_pw, saved_pins):
    if not raw_pw or not saved_pins:
        return False
    clean_raw = str(raw_pw).strip()
    full_sha = hashlib.sha256(clean_raw.encode("utf-8")).hexdigest()
    short_sha24 = full_sha[:24]
    short_sha16 = full_sha[:16]
    md5_h = hashlib.md5(clean_raw.encode("utf-8")).hexdigest()
    for sp in saved_pins:
        p_h, _ = unpack_pin_and_recovery(sp)
        if not p_h:
            continue
        if p_h in {full_sha, short_sha24, short_sha16, md5_h, clean_raw}:
            return True
        if len(p_h) >= 12 and full_sha.startswith(p_h):
            return True
    return False

def has_recovery_set(saved_pins):
    return any(bool(unpack_pin_and_recovery(sp)[1]) for sp in (saved_pins or []))

def check_recovery_word(rec_word, saved_pins):
    r_clean = str(rec_word or "").strip().lower()
    if not r_clean or not saved_pins:
        return False
    target = hash_pw(r_clean)
    return any(unpack_pin_and_recovery(sp)[1] == target for sp in saved_pins)

def generate_invite_code():
    return f"BOX-{secrets.randbelow(900000) + 100000}"

def is_clean_name(name_str):
    s = str(name_str or "").strip()
    return 3 <= len(s) <= 20 and bool(re.match(r"^[a-zA-Z0-9_ ]+$", s))

def _split_member_tokens(raw_members):
    return [t.strip() for t in re.split(r"[|,]", str(raw_members or "")) if t.strip()]

def find_existing_nickname(nick, all_picks, all_leagues):
    low = str(nick or "").strip().lower()
    if not low:
        return "", []
    canon, pins = "", []
    for p in all_picks:
        u = str(p.get("username") or "").strip()
        if u.lower() == low:
            canon = canon or u
            if p.get("pin"):
                pins.append(p["pin"])
    for lg in all_leagues.values():
        for tok in _split_member_tokens(lg.get("members")):
            if tok.startswith("AUTH:"):
                parts = tok.split(":", 2)
                if len(parts) == 3 and parts[1].strip().lower() == low:
                    canon = canon or parts[1].strip()
                    if parts[2].strip():
                        pins.append(parts[2].strip())
    return canon, list(dict.fromkeys(pins))

def record_league_member(league_code, username, all_leagues, packed_pw=""):
    if not supabase or not league_code or league_code not in all_leagues:
        return
    lg = all_leagues[league_code]
    raw_m = str(lg.get("members") or "")
    toks = _split_member_tokens(raw_m)
    low = username.lower()
    updated_toks, found = [], False
    for t in toks:
        if t.startswith("AUTH:"):
            parts = t.split(":", 2)
            if len(parts) >= 2 and parts[1].strip().lower() == low:
                found = True
                pw_keep = packed_pw or (parts[2] if len(parts) == 3 else "")
                updated_toks.append(f"AUTH:{parts[1].strip()}:{pw_keep}")
                continue
        updated_toks.append(t)
    if not found:
        updated_toks.append(f"AUTH:{username}:{packed_pw}")
    new_str = "|".join(updated_toks)
    if new_str != raw_m:
        supabase.table("leagues").update({"members": new_str}).eq("league_name", league_code).execute()
        clear_db_cache()

def get_user_local_leagues(username, all_picks, all_leagues):
    low = str(username or "").strip().lower()
    if not low:
        return []
    res = set()
    for p in all_picks:
        lc = (p.get("league_code") or "GLOBAL").strip().upper()
        if "GLOBAL" not in lc and not lc.startswith("REQ_") and str(p.get("username") or "").strip().lower() == low:
            res.add(lc)
    for lc, lg in all_leagues.items():
        if "GLOBAL" in lc or lc.startswith("REQ_"):
            continue
        if str(lg.get("creator_username") or "").strip().lower() == low:
            res.add(lc)
        for t in _split_member_tokens(lg.get("members")):
            if t.startswith("AUTH:") and len(t.split(":", 2)) >= 2 and t.split(":", 2)[1].strip().lower() == low:
                res.add(lc)
            elif t.lower() == low:
                res.add(lc)
    return sorted(res)

def get_league_roster(league_code, all_leagues, all_picks):
    if not league_code or "GLOBAL" in league_code.upper() or league_code not in all_leagues:
        return []
    lg = all_leagues[league_code]
    roster, seen = [], set()
    def _add(u):
        c = str(u or "").strip()
        if c and ":" not in c and not re.fullmatch(r"[0-9a-f]{16,}", c.lower()) and c.lower() not in seen and c.lower() not in {"system", "admin", "global"}:
            seen.add(c.lower())
            roster.append(c)
    _add(lg.get("creator_username"))
    for t in _split_member_tokens(lg.get("members")):
        if t.startswith(("NOTE:", "PRMREQ:")):
            continue
        if t.startswith("AUTH:") and len(t.split(":", 2)) >= 2:
            _add(t.split(":", 2)[1])
        elif t.startswith("MEMBER:"):
            _add(t.split(":", 1)[1])
        else:
            _add(t)
    for p in all_picks:
        if (p.get("league_code") or "GLOBAL").strip().upper() == league_code:
            _add(p.get("username"))
    return roster

def update_user_credentials_everywhere(username, new_packed_pw, all_leagues):
    if not supabase or not username:
        return
    low = username.strip().lower()
    supabase.table("picks").update({"pin": new_packed_pw}).ilike("username", username.strip()).execute()
    for lc, lg in all_leagues.items():
        raw_m = str(lg.get("members") or "")
        toks = _split_member_tokens(raw_m)
        changed, out_toks = False, []
        for t in toks:
            if t.startswith("AUTH:"):
                parts = t.split(":", 2)
                if len(parts) >= 2 and parts[1].strip().lower() == low:
                    out_toks.append(f"AUTH:{parts[1].strip()}:{new_packed_pw}")
                    changed = True
                    continue
            out_toks.append(t)
        if changed:
            supabase.table("leagues").update({"members": "|".join(out_toks)}).eq("league_name", lc).execute()
    clear_db_cache()

def leave_local_league(league_code, username, all_leagues):
    if not supabase or not league_code or league_code not in all_leagues:
        return
    low = username.strip().lower()
    supabase.table("picks").delete().eq("league_code", league_code).ilike("username", username.strip()).execute()
    raw_m = str(all_leagues[league_code].get("members") or "")
    out_toks = [t for t in _split_member_tokens(raw_m) if not (t.startswith("AUTH:") and len(t.split(":", 2)) >= 2 and t.split(":", 2)[1].strip().lower() == low) and t.lower() != low]
    supabase.table("leagues").update({"members": "|".join(out_toks)}).eq("league_name", league_code).execute()
    clear_db_cache()
