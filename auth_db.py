import os
import re
import random
import hashlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import streamlit as st
from supabase import create_client

SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", ""))
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", ""))
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None

@st.cache_data(ttl=25, show_spinner=False)
def load_data():
    if not supabase:
        return [], {}, []
    try:
        f_res = supabase.table("fights").select("*").order("lock_time").execute().data or []
        l_res = supabase.table("leagues").select("*").execute().data or []
        p_res = supabase.table("picks").select("*").execute().data or []
        lg_map = {str(r["league_name"]).strip().upper(): r for r in l_res if r.get("league_name")}
        return f_res, lg_map, p_res
    except Exception:
        return [], {}, []

def clear_db_cache():
    load_data.clear()

def send_admin_alert_email(subject, body, to_override="", pdf_bytes=None, pdf_filename="poster.pdf"):
    to_addr = (to_override or st.secrets.get("ADMIN_EMAIL", os.environ.get("ADMIN_EMAIL", ""))).strip()
    smtp_user = st.secrets.get("SMTP_USER", os.environ.get("SMTP_USER", "")).strip()
    smtp_pass = st.secrets.get("SMTP_PASS", os.environ.get("SMTP_PASS", "")).strip()
    if not (to_addr and smtp_user and smtp_pass):
        return False
    try:
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = to_addr
        msg.attach(MIMEText(body, "plain", "utf-8"))
        if pdf_bytes:
            part = MIMEApplication(pdf_bytes, _subtype="pdf")
            part.add_header("Content-Disposition", "attachment", filename=pdf_filename)
            msg.attach(part)
        smtp_host = "smtp." + "gmail." + "com"
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=10) as s:
            s.login(smtp_user, smtp_pass)
            s.send_message(msg)
        return True
    except Exception:
        return False
def hash_pw(raw_pw):
    return hashlib.sha256(str(raw_pw or "").strip().encode("utf-8")).hexdigest()[:24]

def _all_hash_variants(raw_str):
    s = str(raw_str or "").strip()
    if not s:
        return set()
    full = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return {s, full, full[:16], full[:24], full[:32]}

def pack_pin_and_recovery(raw_pin, raw_rec=""):
    ph = hash_pw(raw_pin)
    rc = str(raw_rec or "").strip().lower()
    if rc:
        return f"{ph}~R:{hash_pw(rc)}"
    return ph

def unpack_pin_and_recovery(packed_str):
    s = str(packed_str or "").strip()
    if "~R:" in s:
        p_part, r_part = s.split("~R:", 1)
        return p_part, r_part
    return s, ""

def check_pw(raw_input, saved_pins_set):
    if not raw_input or not saved_pins_set:
        return False
    cands = _all_hash_variants(raw_input)
    for sp in saved_pins_set:
        p_hash, _ = unpack_pin_and_recovery(sp)
        if p_hash and p_hash in cands:
            return True
    return False

def has_recovery_set(saved_pins_set):
    return any(unpack_pin_and_recovery(sp)[1] for sp in (saved_pins_set or []))

def check_recovery_word(raw_word, saved_pins_set):
    if not raw_word or not saved_pins_set:
        return False
    cands = _all_hash_variants(str(raw_word).strip().lower())
    return any(unpack_pin_and_recovery(sp)[1] in cands for sp in saved_pins_set)
def generate_invite_code():
    return f"BOX-{random.randint(100000, 999999)}"

def is_clean_name(name_str):
    s = str(name_str or "").strip()
    return bool(3 <= len(s) <= 20 and re.match(r"^[A-Za-z0-9_ ]+$", s))

def find_existing_nickname(target_nick, all_picks, all_leagues):
    tn = str(target_nick or "").strip().lower()
    if not tn:
        return None, set()
    canon = None
    pins = set()
    for p in all_picks:
        u = str(p.get("username") or "").strip()
        if u.lower() == tn:
            canon = canon or u
            if p.get("pin"):
                pins.add(str(p["pin"]))
    for k, lg in all_leagues.items():
        if k == "GLOBAL" or k.startswith("REQ_"):
            continue
        raw_mem = str(lg.get("members") or "")
        for tok in raw_mem.split("|"):
            if tok.startswith("AUTH:"):
                parts = tok.split(":", 2)
                if len(parts) == 3 and parts[1].strip().lower() == tn:
                    canon = canon or parts[1].strip()
                    if parts[2]:
                        pins.add(parts[2])
    return canon, pins
def record_league_member(league_code, username, all_leagues, packed_pin=""):
    if not supabase or not username:
        return
    ul = username.strip().lower()
    existing_packed = packed_pin
    for k, lg in all_leagues.items():
        if k == "GLOBAL" or k.startswith("REQ_"):
            continue
        for tok in str(lg.get("members") or "").split("|"):
            if tok.startswith("AUTH:"):
                parts = tok.split(":", 2)
                if len(parts) == 3 and parts[1].strip().lower() == ul and "~R:" in parts[2]:
                    if not existing_packed or "~R:" not in existing_packed:
                        existing_packed = parts[2]
    if not league_code or league_code == "GLOBAL" or league_code.startswith("REQ_"):
        return
    lg = all_leagues.get(league_code)
    if not lg:
        return
    raw_mem = str(lg.get("members") or "")
    toks = [t for t in raw_mem.split("|") if t]
    toks = [t for t in toks if not (t.startswith("AUTH:") and t.split(":", 2)[1].strip().lower() == ul)]
    toks.append(f"AUTH:{username.strip()}:{existing_packed}")
    supabase.table("leagues").update({"members": "|".join(toks)}).eq("league_name", league_code).execute()
    clear_db_cache()

def get_user_local_leagues(username, all_picks, all_leagues):
    ul = str(username or "").strip().lower()
    found = set()
    for p in all_picks:
        lc = (p.get("league_code") or "GLOBAL").strip().upper()
        if lc != "GLOBAL" and not lc.startswith("REQ_") and str(p.get("username") or "").strip().lower() == ul:
            found.add(lc)
    for k, lg in all_leagues.items():
        if k == "GLOBAL" or k.startswith("REQ_"):
            continue
        if str(lg.get("creator_username") or "").strip().lower() == ul:
            found.add(k)
        for tok in str(lg.get("members") or "").split("|"):
            if tok.startswith("AUTH:") and tok.split(":", 2)[1].strip().lower() == ul:
                found.add(k)
    return sorted(found)

def get_league_roster(league_code, all_leagues, all_picks):
    if league_code == "GLOBAL" or league_code.startswith("REQ_"):
        return []
    lg = all_leagues.get(league_code, {})
    roster = {}
    cr = str(lg.get("creator_username") or "").strip()
    if cr:
        roster[cr.lower()] = cr
    for tok in str(lg.get("members") or "").split("|"):
        if tok.startswith("AUTH:"):
            nm = tok.split(":", 2)[1].strip()
            if nm:
                roster.setdefault(nm.lower(), nm)
    for p in all_picks:
        if (p.get("league_code") or "").strip().upper() == league_code:
            nm = str(p.get("username") or "").strip()
            if nm:
                roster.setdefault(nm.lower(), nm)
    return list(roster.values())

def update_user_credentials_everywhere(username, new_packed_pin, all_leagues):
    if not supabase:
        return
    ul = username.strip().lower()
    supabase.table("picks").update({"pin": new_packed_pin}).ilike("username", username.strip()).execute()
    for k, lg in all_leagues.items():
        if k == "GLOBAL" or k.startswith("REQ_"):
            continue
        raw_mem = str(lg.get("members") or "")
        toks = [t for t in raw_mem.split("|") if t]
        changed = False
        for i, t in enumerate(toks):
            if t.startswith("AUTH:") and t.split(":", 2)[1].strip().lower() == ul:
                toks[i] = f"AUTH:{t.split(':', 2)[1].strip()}:{new_packed_pin}"
                changed = True
        if changed:
            supabase.table("leagues").update({"members": "|".join(toks)}).eq("league_name", k).execute()
    clear_db_cache()

def leave_local_league(league_code, username, all_leagues):
    if not supabase or league_code == "GLOBAL" or league_code.startswith("REQ_"):
        return
    lg = all_leagues.get(league_code, {})
    ul = username.strip().lower()
    toks = [t for t in str(lg.get("members") or "").split("|") if t and not (t.startswith("AUTH:") and t.split(":", 2)[1].strip().lower() == ul)]
    supabase.table("leagues").update({"members": "|".join(toks)}).eq("league_name", league_code).execute()
    supabase.table("picks").delete().eq("league_code", league_code).ilike("username", username.strip()).execute()
    clear_db_cache()
