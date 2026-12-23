import io
import json
import base64
import urllib.parse
import streamlit as st
from PIL import Image, ImageDraw
import qrcode

@st.cache_data(show_spinner=False)
def get_default_brand_logo_b64():
    s = 256
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Dark gold-rimmed rounded badge background
    d.rounded_rectangle([8, 8, s - 8, s - 8], radius=48, fill=(11, 14, 20, 255), outline=(212, 175, 55, 255), width=7)

    # Boxing glove main body (red leather with bright highlight)
    d.rounded_rectangle([62, 46, 194, 158], radius=52, fill=(185, 28, 28, 255), outline=(248, 113, 113, 255), width=4)
    d.ellipse([78, 58, 152, 108], fill=(220, 38, 38, 255))

    # Glove thumb tucked on the left
    d.rounded_rectangle([46, 98, 98, 156], radius=24, fill=(153, 27, 27, 255), outline=(248, 113, 113, 255), width=4)

    # Knuckle crease line
    d.arc([76, 86, 182, 134], start=195, end=345, fill=(127, 29, 29, 255), width=5)

    # Gold-trimmed wrist cuff
    d.rounded_rectangle([74, 154, 182, 204], radius=16, fill=(24, 28, 40, 255), outline=(212, 175, 55, 255), width=5)
    d.line([104, 166, 152, 166], fill=(229, 193, 88, 255), width=4)
    d.line([104, 180, 152, 180], fill=(229, 193, 88, 255), width=4)
    d.line([104, 192, 152, 192], fill=(229, 193, 88, 255), width=4)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")
def encode_logo_to_b64(uploaded_file, max_px=240):
    if not uploaded_file:
        return ""
    try:
        im = Image.open(uploaded_file).convert("RGBA")
        im.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""

def pack_league_branding(prize_txt="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None, hof_txt=""):
    payload = {
        "prize": (prize_txt or "").strip(),
        "logo": (logo_b64 or "").strip(),
        "spon": (spon_txt or "").strip(),
        "slogo": (slogo_b64 or "").strip(),
        "extra": extra_sponsors or [],
        "hof": (hof_txt or "").strip(),
    }
    if not any(payload.values()):
        return ""
    return "JSON:" + json.dumps(payload, separators=(",", ":"))

def unpack_league_branding(raw_note):
    s = str(raw_note or "").strip()
    if not s:
        return "", "", "", "", [], ""
    if s.startswith("JSON:"):
        try:
            d = json.loads(s[5:])
            return (
                d.get("prize", ""),
                d.get("logo", ""),
                d.get("spon", ""),
                d.get("slogo", ""),
                d.get("extra") or [],
                d.get("hof", ""),
            )
        except Exception:
            return "", "", "", "", [], ""
    return s, "", "", "", [], ""
def get_all_sponsors(spon_txt="", slogo_b64="", extra_sp=None):
    slots = []
    if spon_txt or slogo_b64:
        slots.append({"text": spon_txt, "logo": slogo_b64})
    for item in (extra_sp or []):
        if isinstance(item, dict) and (item.get("text") or item.get("logo")):
            slots.append({"text": item.get("text", ""), "logo": item.get("logo", "")})
    return slots

@st.cache_data(show_spinner=False)
def generate_qr_png_bytes(target_url, center_logo_b64=""):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0b0e14", back_color="#ffffff").convert("RGBA")

    if center_logo_b64:
        try:
            badge = Image.open(io.BytesIO(base64.b64decode(center_logo_b64))).convert("RGBA")
            qw, qh = qr_img.size
            bs = int(qw * 0.24)
            badge.thumbnail((bs, bs), Image.LANCZOS)
            pad = 6
            bg = Image.new("RGBA", (badge.width + pad * 2, badge.height + pad * 2), (255, 255, 255, 255))
            bg.paste(badge, (pad, pad), badge)
            qr_img.paste(bg, ((qw - bg.width) // 2, (qh - bg.height) // 2), bg)
        except Exception:
            pass

    out = io.BytesIO()
    qr_img.save(out, format="PNG")
    return out.getvalue()
def build_whatsapp_url(share_text):
    encoded = urllib.parse.quote(str(share_text or ""), safe="")
    wa_base = "https://" + "api.whatsapp." + "com/send?text="
    return f"{wa_base}{encoded}"
