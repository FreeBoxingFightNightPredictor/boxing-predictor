import io
import base64
import urllib.parse
import numpy as np
import qrcode
from PIL import Image, ImageDraw
import streamlit as st


def get_default_brand_logo_b64():
    S = 2
    W, H = 512 * S, 512 * S
    cx, cy = W // 2, H // 2
    y_idx, x_idx = np.ogrid[:H, :W]

    sheen = 0.65 + 0.35 * np.sin(((x_idx * 0.65 + y_idx * 1.15) / float(W + H)) * np.pi * 2.8)
    gold_arr = np.zeros((H, W, 4), dtype=np.uint8)
    gold_arr[..., 0] = np.clip(192 + 63 * sheen, 0, 255)
    gold_arr[..., 1] = np.clip(156 + 68 * sheen, 0, 255)
    gold_arr[..., 2] = np.clip(68 + 55 * sheen, 0, 255)
    gold_arr[..., 3] = 255
    gold_tex = Image.fromarray(gold_arr, "RGBA")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    gold_mask = Image.new("L", (W, H), 0)
    gm = ImageDraw.Draw(gold_mask)

    draw.ellipse([18 * S, 18 * S, W - 18 * S, H - 18 * S], fill="#06070a")
    draw.ellipse([36 * S, 36 * S, W - 36 * S, H - 36 * S], fill="#0d1017")
    gm.ellipse([18 * S, 18 * S, W - 18 * S, H - 18 * S], outline=255, width=7 * S)
    gm.ellipse([35 * S, 35 * S, W - 35 * S, H - 35 * S], outline=255, width=2 * S)

    gx, gy = cx + 8 * S, 138 * S
    draw.rounded_rectangle([gx - 48 * S, gy - 44 * S, gx + 48 * S, gy + 32 * S], radius=32 * S, fill="#7f1d1d")
    gm.rounded_rectangle([gx - 48 * S, gy - 44 * S, gx + 48 * S, gy + 32 * S], radius=32 * S, outline=255, width=3 * S)
    draw.rounded_rectangle([gx - 66 * S, gy - 10 * S, gx - 26 * S, gy + 30 * S], radius=15 * S, fill="#881337")
    gm.rounded_rectangle([gx - 66 * S, gy - 10 * S, gx - 26 * S, gy + 30 * S], radius=15 * S, outline=255, width=3 * S)
    draw.rounded_rectangle([gx - 38 * S, gy + 30 * S, gx + 38 * S, gy + 58 * S], radius=8 * S, fill="#06070a")
    gm.rounded_rectangle([gx - 38 * S, gy + 30 * S, gx + 38 * S, gy + 58 * S], radius=8 * S, outline=255, width=3 * S)

    gm.line([(92 * S, 224 * S), (W - 92 * S, 224 * S)], fill=255, width=2 * S)
    draw.text((cx, 280 * S), "FINAL BELL", fill="#f8fafc", anchor="mm", font_size=60 * S)
    gm.text((cx, 342 * S), "P R E D I C T O R", fill=255, anchor="mm", font_size=26 * S)
    gm.line([(130 * S, 376 * S), (W - 130 * S, 376 * S)], fill=255, width=2 * S)

    draw.rounded_rectangle([184 * S, 396 * S, W - 184 * S, 428 * S], radius=16 * S, fill="#7f1d1d")
    gm.rounded_rectangle([184 * S, 396 * S, W - 184 * S, 428 * S], radius=16 * S, outline=255, width=2 * S)
    draw.text((cx, 412 * S), "100% FREE", fill="#ffffff", anchor="mm", font_size=16 * S)

    canvas = Image.composite(gold_tex, canvas, gold_mask).resize((256, 256), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def encode_logo_to_b64(uploaded_file):
    if not uploaded_file:
        return ""
    try:
        uploaded_file.seek(0)
        img = Image.open(uploaded_file).convert("RGBA")
        img.thumbnail((160, 160))
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""


def pack_league_branding(prize_txt="", logo_b64="", sponsor_txt="", sponsor_logo_b64="", sponsors_list=None, hof_txt=""):
    parts = [(prize_txt or "").strip()]
    if logo_b64:
        parts.append(f"LOGO::{logo_b64}")
    if (sponsor_txt or "").strip():
        parts.append(f"SPON::{sponsor_txt.strip()}")
    if sponsor_logo_b64:
        parts.append(f"SLOGO::{sponsor_logo_b64}")
    for idx, sp_item in enumerate(sponsors_list or []):
        st_v = (sp_item.get("text") or "").strip()
        sl_v = sp_item.get("logo") or ""
        if st_v:
            parts.append(f"SPON{idx+2}::{st_v}")
        if sl_v:
            parts.append(f"SLOGO{idx+2}::{sl_v}")
    if (hof_txt or "").strip():
        parts.append(f"HOF::{hof_txt.strip()}")
    return "::".join(parts)


def unpack_league_branding(raw_val):
    s = (raw_val or "").strip()
    if not s:
        return "", "", "", "", [], ""
    segs = s.split("::")
    prize = segs[0].strip()
    logo_b64, spon_txt, slogo_b64, hof_txt = "", "", "", ""
    s2_t, s2_l, s3_t, s3_l = "", "", "", ""
    i = 1
    while i < len(segs) - 1:
        tag, val = segs[i], segs[i + 1]
        if tag == "LOGO":
            logo_b64 = val
        elif tag == "SPON":
            spon_txt = val
        elif tag == "SLOGO":
            slogo_b64 = val
        elif tag == "SPON2":
            s2_t = val
        elif tag == "SLOGO2":
            s2_l = val
        elif tag == "SPON3":
            s3_t = val
        elif tag == "SLOGO3":
            s3_l = val
        elif tag == "HOF":
            hof_txt = val
        i += 2
    extra = []
    if s2_t or s2_l:
        extra.append({"text": s2_t, "logo": s2_l})
    if s3_t or s3_l:
        extra.append({"text": s3_t, "logo": s3_l})
    return prize, logo_b64, spon_txt, slogo_b64, extra, hof_txt


def get_all_sponsors(spon_txt, slogo_b64, extra_sponsors):
    items = []
    if spon_txt or slogo_b64:
        items.append({"text": spon_txt, "logo": slogo_b64})
    for ex in extra_sponsors or []:
        if ex.get("text") or ex.get("logo"):
            items.append(ex)
    return items


def generate_qr_png_bytes(url, logo_b64=""):
    qr = qrcode.QRCode(version=2, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#06070a", back_color="#ffffff").convert("RGBA")
    active_logo = logo_b64 or get_default_brand_logo_b64()
    if active_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(active_logo))).convert("RGBA")
            sz = img.size[0] // 4
            lg.thumbnail((sz, sz))
            pad = Image.new("RGBA", (lg.size[0] + 10, lg.size[1] + 10), "#ffffff")
            pad.paste(lg, (5, 5), lg)
            img.paste(pad, ((img.size[0] - pad.size[0]) // 2, (img.size[1] - pad.size[1]) // 2), pad)
        except Exception:
            pass
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_a4_poster_pdf_bytes(league_code, invite_code, url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    w, h = 1240, 1754
    poster = Image.new("RGB", (w, h), "#06070a")
    draw = ImageDraw.Draw(poster)
    draw.rectangle([34, 34, w - 34, h - 34], outline="#d4af37", width=10)
    draw.rectangle([48, 48, w - 48, 375], fill="#0d1017", outline="#8c6d1f", width=3)
    draw.rectangle([48, 355, w - 48, 375], fill="#7f1d1d")
    active_logo = logo_b64 or get_default_brand_logo_b64()
    y_cursor = 125
    if active_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(active_logo))).convert("RGBA")
            lg.thumbnail((175, 175))
            poster.paste(lg, ((w - lg.size[0]) // 2, 56), lg)
            y_cursor = 262
        except Exception:
            pass
    draw.text((w // 2, y_cursor), "FINAL BELL BOXING PREDICTOR", fill="#ffffff", anchor="mm", font_size=40)
    draw.text((w // 2, y_cursor + 56), f"OFFICIAL PRIVATE LEAGUE: {league_code}", fill="#e5c158", anchor="mm", font_size=34)
    qr_img = Image.open(io.BytesIO(generate_qr_png_bytes(url, active_logo))).convert("RGB").resize((630, 630))
    draw.rectangle([(w - 654) // 2, 405, (w + 654) // 2, 1059], outline="#d4af37", width=6)
    poster.paste(qr_img, ((w - 630) // 2, 417))
    draw.text((w // 2, 1115), "SCAN WITH YOUR PHONE CAMERA TO ENTER (100% FREE)", fill="#4ade80", anchor="mm", font_size=31)
    draw.text((w // 2, 1190), f"LEAGUE: {league_code}   |   CODE: {invite_code}", fill="#e5c158", anchor="mm", font_size=38)
    if prize_note:
        draw.text((w // 2, 1265), f"GROUP PRIZE: {prize_note[:52]}", fill="#ffffff", anchor="mm", font_size=30)
    draw.text((w // 2, 1345), "WIN = +5 PTS  |  METHOD = +3 PTS  |  ROUND BAND = +5 PTS", fill="#cbd5e1", anchor="mm", font_size=25)
    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        draw.rectangle([72, 1410, w - 72, 1605], fill="#0d1017", outline="#d4af37", width=3)
        draw.text((w // 2, 1440), "OFFICIAL LOCAL SPONSORS" if len(all_sp) > 1 else "OFFICIAL LOCAL SPONSOR", fill="#e5c158", anchor="mm", font_size=22)
        col_w = (w - 160) // len(all_sp)
        for idx, sp in enumerate(all_sp[:3]):
            scx = 80 + col_w * idx + col_w // 2
            if sp.get("text"):
                draw.text((scx, 1515), sp["text"][:30], fill="#ffffff", anchor="mm", font_size=22)
    draw.text((w // 2, 1668), "100% Free to Play  |  Entertainment Only  |  18+ GambleAware.org", fill="#94a3b8", anchor="mm", font_size=23)
    buf = io.BytesIO()
    poster.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()


def build_whatsapp_url(msg_text):
    return urllib.parse.urlunparse(("https", "api." + "whatsapp." + "com", "/send", "", urllib.parse.urlencode({"text": msg_text}), ""))
