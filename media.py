import os
import io
import re
import json
import base64
import urllib.parse
import numpy as np
import qrcode
import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def _ascii_clean(txt):
    return re.sub(r"[^\x20-\x7E]", "", str(txt or "").replace("•", "|").replace("—", "-").replace("–", "-")).strip()

def load_pill_font(size, bold=True):
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    )
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()

def build_whatsapp_url(text_msg):
    return "https://whatsapp.com" + "/send?text=" + urllib.parse.quote(str(text_msg or ""), safe="")

def encode_logo_to_b64(uploaded_file, max_px=260):
    if not uploaded_file:
        return ""
    try:
        img = Image.open(uploaded_file).convert("RGBA")
        img.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""
def _metallic_brass_layer(sz, cx):
    y_g, x_g = np.ogrid[:sz, :sz]
    nx = (x_g - cx) / 290.0
    base_shade = np.clip(1.0 - 0.55 * (nx ** 2), 0.25, 1.0)
    spec_main = np.exp(-((nx + 0.28) / 0.16) ** 2) * 0.65
    spec_rim = np.exp(-((nx - 0.62) / 0.14) ** 2) * 0.28
    lum = np.clip(base_shade * 0.78 + spec_main + spec_rim, 0.0, 1.25)

    arr = np.zeros((sz, sz, 4), dtype=np.uint8)
    arr[..., 0] = np.clip(lum * 228 + spec_main * 55, 0, 255).astype(np.uint8)
    arr[..., 1] = np.clip(lum * 176 + spec_main * 68, 0, 255).astype(np.uint8)
    arr[..., 2] = np.clip(lum * 42 + spec_main * 115, 0, 255).astype(np.uint8)
    arr[..., 3] = 255
    return Image.fromarray(arr, "RGBA")

@st.cache_data(show_spinner=False)
def get_default_brand_logo_b64():
    for fname in ["logo.png", "brand_logo.png"]:
        if os.path.exists(fname):
            try:
                with open(fname, "rb") as f:
                    return base64.b64encode(f.read()).decode("ascii")
            except Exception:
                pass
    sz = 600
    y_g, x_g = np.ogrid[:sz, :sz]
    dist = np.sqrt(((x_g - sz * 0.5) / (sz * 0.48)) ** 2 + ((y_g - sz * 0.42) / (sz * 0.46)) ** 2)
    spot = np.clip(1.0 - dist, 0.0, 1.0) ** 1.7

    bg = np.zeros((sz, sz, 4), dtype=np.uint8)
    bg[..., 0] = (12 + spot * 115).astype(np.uint8)
    bg[..., 1] = (15 + spot * 16).astype(np.uint8)
    bg[..., 2] = (24 + spot * 24).astype(np.uint8)
    bg[..., 3] = 255

    mask = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(mask).rounded_rectangle([12, 12, sz - 12, sz - 12], radius=120, fill=255)
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    img.paste(Image.fromarray(bg, "RGBA"), (0, 0), mask)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([12, 12, sz - 12, sz - 12], radius=120, outline=(212, 175, 55), width=13)
    d.rounded_rectangle([33, 33, sz - 33, sz - 33], radius=100, outline=(138, 108, 32), width=4)

    cx = 315
    shd = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shd)
    sd.rounded_rectangle([160, 388, 470, 432], radius=14, fill=(0, 0, 0, 200))
    sd.pieslice([195, 162, 435, 395], start=180, end=360, fill=(0, 0, 0, 170))
    img = Image.alpha_composite(img, shd.filter(ImageFilter.GaussianBlur(13)))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([155, 384, 475, 421], radius=11, fill=(78, 34, 14), outline=(212, 175, 55), width=4)
    d.rounded_rectangle([178, 369, 452, 388], radius=7, fill=(112, 52, 20), outline=(243, 217, 139), width=3)

    bell_mask = Image.new("L", (sz, sz), 0)
    bm = ImageDraw.Draw(bell_mask)
    bm.pieslice([198, 158, 432, 382], start=180, end=360, fill=255)
    bm.polygon([(198, 270), (432, 270), (455, 352), (175, 352)], fill=255)
    bm.rounded_rectangle([166, 346, 464, 372], radius=12, fill=255)
    bm.rectangle([303, 128, 327, 162], fill=255)
    bm.ellipse([296, 111, 334, 139], fill=255)

    img.paste(_metallic_brass_layer(sz, cx), (0, 0), bell_mask)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([166, 346, 464, 372], radius=12, outline=(254, 240, 138), width=4)
    d.line([(191, 298), (439, 298)], fill=(120, 88, 20), width=4)
    d.line([(191, 302), (439, 302)], fill=(254, 240, 138), width=3)
    d.ellipse([296, 111, 334, 139], outline=(254, 240, 138), width=4)

    d.line([(82, 180), (178, 252)], fill=(229, 193, 88), width=13)
    d.line([(82, 180), (178, 252)], fill=(138, 56, 14), width=7)
    d.rounded_rectangle([159, 229, 196, 279], radius=9, fill=(120, 48, 12), outline=(254, 240, 138), width=4)

    glow = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([165, 232, 230, 298], fill=(254, 240, 138, 210))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(13)))
    d = ImageDraw.Draw(img)
    d.ellipse([186, 254, 209, 277], fill=(255, 255, 255))

    for rad, w_arc, col in [(85, 8, (254, 240, 138)), (118, 7, (212, 175, 55)), (150, 5, (180, 140, 38))]:
        d.arc([390 - rad, 215 - rad, 390 + rad, 215 + rad], start=295, end=355, fill=col, width=w_arc)

    d.text((sz // 2, 492), "FINAL BELL", fill=(254, 240, 138), font=load_pill_font(54, True), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")
def pack_league_branding(prize_txt="", logo_b64="", spon_txt="", slogo_b64="", extra_sp=None, hof_txt=""):
    payload = {
        "p": str(prize_txt or "").strip(),
        "l": str(logo_b64 or "").strip(),
        "s": str(spon_txt or "").strip(),
        "sl": str(slogo_b64 or "").strip(),
        "ex": extra_sp or [],
        "h": str(hof_txt or "").strip(),
    }
    if not any([payload["p"], payload["l"], payload["s"], payload["sl"], payload["ex"], payload["h"]]):
        return ""
    return "BRANDJSON:" + json.dumps(payload, separators=(",", ":"))

def unpack_league_branding(raw_val):
    s = str(raw_val or "").strip()
    if s.startswith("BRANDJSON:"):
        try:
            d = json.loads(s[len("BRANDJSON:"):])
            return d.get("p", ""), d.get("l", ""), d.get("s", ""), d.get("sl", ""), d.get("ex", []), d.get("h", "")
        except Exception:
            return "", "", "", "", [], ""
    return s, "", "", "", [], ""

def get_all_sponsors(spon_txt="", slogo_b64="", extra_sp=None):
    out = []
    if spon_txt or slogo_b64:
        out.append({"text": str(spon_txt or "").strip(), "logo": str(slogo_b64 or "").strip()})
    for item in (extra_sp or []):
        if isinstance(item, dict) and (item.get("text") or item.get("logo")):
            out.append({"text": str(item.get("text") or "").strip(), "logo": str(item.get("logo") or "").strip()})
    return out

@st.cache_data(show_spinner=False)
def generate_qr_png_bytes(url_str, center_logo_b64=""):
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=3)
    qr.add_data(url_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0b0e14", back_color="#ffffff").convert("RGBA")
    b64_use = center_logo_b64 or get_default_brand_logo_b64()
    if b64_use:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(b64_use))).convert("RGBA")
            sz = int(img.width * 0.24)
            lg.thumbnail((sz, sz), Image.LANCZOS)
            pad = 8
            bg = Image.new("RGBA", (lg.width + pad * 2, lg.height + pad * 2), (255, 255, 255, 255))
            bg.paste(lg, (pad, pad), lg)
            img.paste(bg, ((img.width - bg.width) // 2, (img.height - bg.height) // 2), bg)
        except Exception:
            pass
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
@st.cache_data(show_spinner=False)
def build_qr_flyer_pdf_bytes(league_code, invite_code, join_url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    w, h = 1240, 1754
    img = Image.new("RGB", (w, h), (10, 13, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([28, 28, w - 28, h - 28], outline=(212, 175, 55), width=8)
    d.rectangle([46, 46, w - 46, h - 46], outline=(120, 96, 32), width=3)

    d.rounded_rectangle([210, 74, w - 210, 136], radius=24, fill=(136, 19, 19), outline=(212, 175, 55), width=3)
    d.text((w // 2, 105), "100% FREE TO PLAY  |  OFFICIAL FIGHT NIGHT PREDICTOR", fill=(254, 240, 138), font=load_pill_font(24, True), anchor="mm")

    y = 165
    badge_b64 = logo_b64 or get_default_brand_logo_b64()
    try:
        lg = Image.open(io.BytesIO(base64.b64decode(badge_b64))).convert("RGBA")
        lg.thumbnail((165, 165), Image.LANCZOS)
        img.paste(lg, ((w - lg.width) // 2, y), lg)
        y += lg.height + 18
    except Exception:
        pass

    lg_clean = _ascii_clean(league_code or "FIGHT NIGHT").upper()
    d.text((w // 2, y), lg_clean, fill=(229, 193, 88), font=load_pill_font(62, True), anchor="mt")
    y += 76
    d.text((w // 2, y), "SCAN QR CODE TO LOCK IN YOUR PICKS", fill=(226, 232, 240), font=load_pill_font(28, True), anchor="mt")
    y += 52

    qr_raw = Image.open(io.BytesIO(generate_qr_png_bytes(join_url, badge_b64))).convert("RGBA").resize((470, 470), Image.NEAREST)
    qx = (w - 530) // 2
    d.rounded_rectangle([qx, y, qx + 530, y + 530], radius=32, fill=(255, 255, 255), outline=(212, 175, 55), width=6)
    img.paste(qr_raw, (qx + 30, y + 30), qr_raw)
    y += 556

    d.rounded_rectangle([170, y, w - 170, y + 74], radius=20, fill=(20, 26, 40), outline=(212, 175, 55), width=4)
    d.text((w // 2, y + 37), f"LEAGUE: {lg_clean}   |   CODE: {_ascii_clean(invite_code)}", fill=(255, 255, 255), font=load_pill_font(32, True), anchor="mm")
    y += 96

    pz_clean = _ascii_clean(prize_note)
    if pz_clean:
        d.rounded_rectangle([170, y, w - 170, y + 66], radius=16, fill=(42, 32, 12), outline=(212, 175, 55), width=3)
        d.text((w // 2, y + 33), f"PRIZE: {pz_clean}", fill=(254, 240, 138), font=load_pill_font(26, True), anchor="mm")
        y += 86

    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        sp_names = [_ascii_clean(s.get("text")) for s in all_sp if _ascii_clean(s.get("text"))]
        if sp_names:
            d.text((w // 2, y + 18), "OFFICIAL SPONSOR: " + " | ".join(sp_names[:2]), fill=(229, 193, 88), font=load_pill_font(24, True), anchor="mm")

    d.text((w // 2, h - 72), "100% Free-to-Play Skill Game | Watch Live Standings on the Venue TV | Final Bell Predictor", fill=(100, 116, 139), font=load_pill_font(19, False), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()

@st.cache_data(show_spinner=False)
def build_table_tent_png_bytes(league_code, invite_code, join_url, prize_note="", logo_b64="", spon_txt=""):
    w, h = 900, 1200
    img = Image.new("RGB", (w, h), (11, 14, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, w - 20, h - 20], outline=(212, 175, 55), width=6)
    d.rounded_rectangle([140, 48, w - 140, 98], radius=18, fill=(136, 19, 19), outline=(212, 175, 55), width=3)
    d.text((w // 2, 73), "SCAN TO PLAY FREE  |  FIGHT NIGHT PREDICTOR", fill=(254, 240, 138), font=load_pill_font(22, True), anchor="mm")

    badge_b64 = logo_b64 or get_default_brand_logo_b64()
    y = 122
    try:
        lg = Image.open(io.BytesIO(base64.b64decode(badge_b64))).convert("RGBA")
        lg.thumbnail((120, 120), Image.LANCZOS)
        img.paste(lg, ((w - lg.width) // 2, y), lg)
        y += lg.height + 16
    except Exception:
        pass

    lg_clean = _ascii_clean(league_code or "FIGHT NIGHT").upper()
    d.text((w // 2, y), lg_clean, fill=(229, 193, 88), font=load_pill_font(46, True), anchor="mt")
    y += 62
    qr_raw = Image.open(io.BytesIO(generate_qr_png_bytes(join_url, badge_b64))).convert("RGBA").resize((460, 460), Image.NEAREST)
    qx = (w - 500) // 2
    d.rounded_rectangle([qx, y, qx + 500, y + 500], radius=26, fill=(255, 255, 255), outline=(212, 175, 55), width=5)
    img.paste(qr_raw, (qx + 20, y + 20), qr_raw)
    y += 522

    d.rounded_rectangle([130, y, w - 130, y + 66], radius=16, fill=(20, 26, 40), outline=(212, 175, 55), width=3)
    d.text((w // 2, y + 33), f"LEAGUE: {lg_clean}  |  CODE: {_ascii_clean(invite_code)}", fill=(255, 255, 255), font=load_pill_font(28, True), anchor="mm")
    y += 84

    pz_clean = _ascii_clean(prize_note)
    if pz_clean:
        d.text((w // 2, y + 18), f"PRIZE: {pz_clean}", fill=(254, 240, 138), font=load_pill_font(25, True), anchor="mm")
        y += 46
    sp_clean = _ascii_clean(spon_txt)
    if sp_clean:
        d.text((w // 2, y + 18), f"SPONSOR: {sp_clean}", fill=(203, 213, 225), font=load_pill_font(22, True), anchor="mm")

    d.text((w // 2, h - 42), "100% Free Skill Game | Watch Live Standings on the Venue TV", fill=(148, 163, 184), font=load_pill_font(19, False), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
