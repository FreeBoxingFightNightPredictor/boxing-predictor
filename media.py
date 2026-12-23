import io
import os
import json
import base64
import urllib.parse
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import qrcode

def load_pill_font(size_px, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size_px)
            except Exception:
                pass
    return ImageFont.load_default()

@st.cache_data(show_spinner=False)
def get_default_brand_logo_b64():
    s = 256
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, s - 8, s - 8], radius=48, fill=(11, 14, 20, 255), outline=(212, 175, 55, 255), width=7)
    d.rounded_rectangle([62, 46, 194, 158], radius=52, fill=(185, 28, 28, 255), outline=(248, 113, 113, 255), width=4)
    d.ellipse([78, 58, 152, 108], fill=(220, 38, 38, 255))
    d.rounded_rectangle([46, 98, 98, 156], radius=24, fill=(153, 27, 27, 255), outline=(248, 113, 113, 255), width=4)
    d.arc([76, 86, 182, 134], start=195, end=345, fill=(127, 29, 29, 255), width=5)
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
@st.cache_data(show_spinner=False)
def build_qr_flyer_pdf_bytes(league_name, invite_code, join_url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    w, h = 1240, 1754
    poster = Image.new("RGB", (w, h), (11, 14, 20))
    d = ImageDraw.Draw(poster)
    d.rectangle([36, 36, w - 36, h - 36], outline=(212, 175, 55), width=8)
    f_xl = load_pill_font(68, True)
    f_lg = load_pill_font(46, True)
    f_md = load_pill_font(34, True)
    f_sm = load_pill_font(28, False)

    y_cur = 90
    if logo_b64:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(logo_b64))).convert("RGBA")
            lg.thumbnail((170, 170), Image.LANCZOS)
            poster.paste(lg, ((w - lg.width) // 2, y_cur), lg)
            y_cur += lg.height + 24
        except Exception:
            pass

    d.text((w // 2, y_cur), "FINAL BELL FIGHT NIGHT", fill=(229, 193, 88), font=f_xl, anchor="mt")
    y_cur += 85
    d.text((w // 2, y_cur), f"LEAGUE: {league_name}", fill=(255, 255, 255), font=f_lg, anchor="mt")
    y_cur += 75
    d.text((w // 2, y_cur), f"INVITE CODE: {invite_code}", fill=(253, 230, 138), font=f_md, anchor="mt")
    y_cur += 80

    qr_png = generate_qr_png_bytes(join_url, logo_b64 or get_default_brand_logo_b64())
    qr_im = Image.open(io.BytesIO(qr_png)).convert("RGB").resize((640, 640), Image.NEAREST)
    poster.paste(qr_im, ((w - 640) // 2, y_cur))
    y_cur += 680

    d.text((w // 2, y_cur), "SCAN CAMERA TO ENTER PICKS FREE", fill=(229, 193, 88), font=f_md, anchor="mt")
    y_cur += 65
    if prize_note:
        d.text((w // 2, y_cur), f"PRIZE: {prize_note[:55]}", fill=(255, 255, 255), font=f_md, anchor="mt")
        y_cur += 60
    if spon_txt:
        d.text((w // 2, y_cur), f"SPONSOR: {spon_txt[:60]}", fill=(203, 213, 225), font=f_sm, anchor="mt")

    pdf_buf = io.BytesIO()
    poster.save(pdf_buf, format="PDF", resolution=150.0)
    return pdf_buf.getvalue()
def build_whatsapp_url(share_text):
    encoded = urllib.parse.quote(str(share_text or ""), safe="")
    wa_base = "https://" + "api.whatsapp." + "com/send?text="
    return f"{wa_base}{encoded}"
def draw_sponsor_footer_strip(draw_obj, canvas_w, y_top, spon_txt="", slogo_b64="", extra_sponsors=None):
    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if not all_sp:
        return y_top
    f_sp = load_pill_font(26, True)
    labels = [s.get("text", "").strip() for s in all_sp if s.get("text", "").strip()]
    if labels:
        draw_obj.text((canvas_w // 2, y_top), "SPONSORED BY: " + " • ".join(labels[:3]), fill=(229, 193, 88), font=f_sp, anchor="mt")
        return y_top + 42
    return y_top

build_whatsapp_share_url = build_whatsapp_url
get_logo_b64 = get_default_brand_logo_b64
