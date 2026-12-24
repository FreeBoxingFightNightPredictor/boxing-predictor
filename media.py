import os
import io
import json
import base64
import urllib.parse
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def load_pill_font(size=24, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if bold else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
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

def _draw_default_logo_png():
    sz = 1200
    y_g, x_g = np.ogrid[:sz, :sz]
    dist = np.sqrt(((x_g - sz * 0.52) / (sz * 0.48)) ** 2 + ((y_g - sz * 0.36) / (sz * 0.46)) ** 2)
    spot = np.clip(1.0 - dist, 0.0, 1.0) ** 1.6
    bg_arr = np.zeros((sz, sz, 4), dtype=np.uint8)
    bg_arr[..., 0] = (14 + spot * 118).astype(np.uint8)
    bg_arr[..., 1] = (18 + spot * 18).astype(np.uint8)
    bg_arr[..., 2] = (28 + spot * 26).astype(np.uint8)
    bg_arr[..., 3] = 255
    base = Image.fromarray(bg_arr, "RGBA")

    mask = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(mask).rounded_rectangle([24, 24, sz - 24, sz - 24], radius=240, fill=255)
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    img.paste(base, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # Double metallic gold championship border & floor plinth
    d.rounded_rectangle([24, 24, sz - 24, sz - 24], radius=240, outline=(212, 175, 55), width=26)
    d.rounded_rectangle([66, 66, sz - 66, sz - 66], radius=200, outline=(138, 108, 32), width=8)
    d.rectangle([90, 875, sz - 90, 905], fill=(212, 175, 55))

    # Soft drop shadow layer for official & bell
    shd = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shd)
    sd.ellipse([245, 225, 445, 425], fill=(0, 0, 0, 160))
    sd.polygon([(140, 875), (195, 465), (505, 465), (560, 875)], fill=(0, 0, 0, 170))
    sd.pieslice([690, 515, 995, 815], start=180, end=360, fill=(0, 0, 0, 180))
    img = Image.alpha_composite(img, shd.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(img)

    # Smartly dressed official (tailored dark suit, crisp white shirt, satin lapels & crimson bow tie)
    d.ellipse([235, 210, 435, 410], fill=(238, 198, 168), outline=(180, 140, 110), width=5)
    d.pieslice([232, 198, 438, 355], start=180, end=360, fill=(22, 26, 36))
    d.polygon([(130, 875), (185, 455), (495, 455), (550, 875)], fill=(18, 22, 32), outline=(65, 75, 95))
    d.polygon([(275, 455), (405, 455), (340, 710)], fill=(248, 250, 252))
    d.polygon([(275, 455), (242, 575), (340, 710)], fill=(30, 36, 50))
    d.polygon([(405, 455), (438, 575), (340, 710)], fill=(30, 36, 50))
    d.polygon([(296, 468), (340, 488), (296, 508)], fill=(195, 28, 34))
    d.polygon([(384, 468), (340, 488), (384, 508)], fill=(195, 28, 34))
    d.ellipse([327, 475, 353, 501], fill=(243, 217, 139))

    # Raised sleeve, white cuff & mahogany mallet striking the brass bell
    d.line([(455, 545), (605, 445)], fill=(18, 22, 32), width=66)
    d.ellipse([580, 415, 636, 471], fill=(248, 250, 252))
    d.ellipse([604, 402, 660, 458], fill=(238, 198, 168))
    d.line([(632, 430), (725, 560)], fill=(229, 193, 88), width=22)
    d.rounded_rectangle([692, 525, 758, 608], radius=16, fill=(138, 56, 14), outline=(254, 240, 138), width=7)

    # 3D-shaded brass ringside bell with specular highlight & impact glow
    d.rounded_rectangle([670, 822, 1020, 875], radius=16, fill=(110, 78, 20), outline=(212, 175, 55), width=6)
    d.pieslice([700, 505, 990, 800], start=180, end=360, fill=(212, 175, 55), outline=(254, 240, 138), width=10)
    d.polygon([(700, 652), (990, 652), (1018, 782), (672, 782)], fill=(184, 144, 34))
    d.rounded_rectangle([660, 772, 1030, 822], radius=22, fill=(243, 217, 139), outline=(138, 108, 32), width=8)
    d.arc([735, 540, 935, 740], start=192, end=258, fill=(255, 252, 235), width=22)
    d.ellipse([818, 462, 872, 514], fill=(243, 217, 139), outline=(138, 108, 32), width=7)

    glow = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([695, 515, 815, 635], fill=(254, 240, 138, 190))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(img)
    d.ellipse([735, 555, 775, 595], fill=(255, 255, 255))
    d.arc([880, 355, 1095, 570], start=282, end=352, fill=(254, 240, 138), width=16)

    f_fb = load_pill_font(104, True)
    d.text((sz // 2, 1005), "FINAL BELL", fill=(254, 240, 138), font=f_fb, anchor="mm")

    out = img.resize((320, 320), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
def get_default_brand_logo_b64():
    if os.path.exists("logo.png"):
        try:
            img = Image.open("logo.png").convert("RGBA")
            img.thumbnail((320, 320), Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            return base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass
    return base64.b64encode(_draw_default_logo_png()).decode("ascii")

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

def pack_league_branding(prize="", logo_b64="", sponsor_txt="", sponsor_logo_b64="", extra_sponsors=None, hof_txt=""):
    payload = {
        "p": str(prize or "").strip(),
        "l": str(logo_b64 or "").strip(),
        "s": str(sponsor_txt or "").strip(),
        "sl": str(sponsor_logo_b64 or "").strip(),
        "ex": extra_sponsors or [],
        "h": str(hof_txt or "").strip(),
    }
    return "BRANDJSON:" + json.dumps(payload, separators=(",", ":"))

def unpack_league_branding(raw_str):
    s = str(raw_str or "").strip()
    if s.startswith("BRANDJSON:"):
        try:
            d = json.loads(s[10:])
            return d.get("p", ""), d.get("l", ""), d.get("s", ""), d.get("sl", ""), d.get("ex", []), d.get("h", "")
        except Exception:
            return "", "", "", "", [], ""
    return s, "", "", "", [], ""

def get_all_sponsors(spon_txt="", slogo_b64="", extra_sponsors=None):
    out = []
    if spon_txt or slogo_b64:
        out.append({"text": str(spon_txt or "").strip(), "logo": str(slogo_b64 or "").strip()})
    for item in (extra_sponsors or []):
        if isinstance(item, dict) and (item.get("text") or item.get("logo")):
            out.append({"text": str(item.get("text") or "").strip(), "logo": str(item.get("logo") or "").strip()})
    return out

def build_whatsapp_url(text_msg):
    return "https://whatsapp.com" + "/send?text=" + urllib.parse.quote(str(text_msg or ""), safe="")

def generate_qr_png_bytes(url_str, center_logo_b64=""):
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=12, border=3)
    qr.add_data(url_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0b0e14", back_color="#ffffff").convert("RGBA")
    if center_logo_b64:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(center_logo_b64))).convert("RGBA")
            sz = int(img.width * 0.24)
            lg.thumbnail((sz, sz), Image.LANCZOS)
            pad = 10
            bg = Image.new("RGBA", (lg.width + pad * 2, lg.height + pad * 2), (255, 255, 255, 255))
            bg.paste(lg, (pad, pad), lg)
            img.paste(bg, ((img.width - bg.width) // 2, (img.height - bg.height) // 2), bg)
        except Exception:
            pass
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
def build_qr_flyer_pdf_bytes(league_code, invite_code, join_url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    w, h = 1240, 1754
    img = Image.new("RGB", (w, h), (10, 13, 20))
    d = ImageDraw.Draw(img)

    d.rectangle([28, 28, w - 28, h - 28], outline=(212, 175, 55), width=8)
    d.rectangle([46, 46, w - 46, h - 46], outline=(120, 96, 32), width=3)

    d.rounded_rectangle([240, 74, w - 240, 134], radius=24, fill=(136, 19, 19), outline=(212, 175, 55), width=3)
    f_rib = load_pill_font(26, True)
    d.text((w // 2, 104), "FREE TO PLAY  •  OFFICIAL FIGHT NIGHT PREDICTOR", fill=(254, 240, 138), font=f_rib, anchor="mm")

    y = 165
    badge_b64 = logo_b64 or get_default_brand_logo_b64()
    try:
        lg = Image.open(io.BytesIO(base64.b64decode(badge_b64))).convert("RGBA")
        lg.thumbnail((170, 170), Image.LANCZOS)
        frame_w, frame_h = lg.width + 28, lg.height + 28
        fx = (w - frame_w) // 2
        d.rounded_rectangle([fx, y, fx + frame_w, y + frame_h], radius=26, fill=(18, 23, 36), outline=(212, 175, 55), width=4)
        img.paste(lg, (fx + 14, y + 14), lg)
        y += frame_h + 26
    except Exception:
        y += 20

    f_title = load_pill_font(62, True)
    f_sub = load_pill_font(30, True)
    d.text((w // 2, y), str(league_code or "FIGHT NIGHT").upper(), fill=(229, 193, 88), font=f_title, anchor="mt")
    y += 76
    d.text((w // 2, y), "CAN YOU CALL EVERY WINNER & ROUND?", fill=(226, 232, 240), font=f_sub, anchor="mt")
    y += 62

    qr_raw = Image.open(io.BytesIO(generate_qr_png_bytes(join_url, badge_b64))).convert("RGBA")
    qr_raw = qr_raw.resize((520, 520), Image.NEAREST)
    card_x1, card_y1, card_x2, card_y2 = (w - 580) // 2, y, (w + 580) // 2, y + 580
    d.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=32, fill=(255, 255, 255), outline=(212, 175, 55), width=6)
    img.paste(qr_raw, (card_x1 + 30, card_y1 + 30), qr_raw)
    y = card_y2 + 28

    f_code = load_pill_font(34, True)
    d.rounded_rectangle([180, y, w - 180, y + 76], radius=20, fill=(20, 26, 40), outline=(212, 175, 55), width=4)
    d.text((w // 2, y + 38), f"LEAGUE: {league_code}   |   CODE: {invite_code}", fill=(255, 255, 255), font=f_code, anchor="mm")
    y += 104

    steps = [("1. SCAN QR", "Open on your phone\nin 2 seconds"), ("2. PICK BOUTS", "+5 Win • +3 Method\n+5 Round Band"), ("3. TOP THE TABLE", "Watch live updates\non the venue TV")]
    f_st_h, f_st_b = load_pill_font(24, True), load_pill_font(20, False)
    box_w, gap = 340, 30
    start_x = (w - (box_w * 3 + gap * 2)) // 2
    for i, (sh, sb) in enumerate(steps):
        bx = start_x + i * (box_w + gap)
        d.rounded_rectangle([bx, y, bx + box_w, y + 132], radius=18, fill=(16, 21, 33), outline=(45, 58, 84), width=3)
        d.text((bx + box_w // 2, y + 30), sh, fill=(229, 193, 88), font=f_st_h, anchor="mm")
        d.multiline_text((bx + box_w // 2, y + 84), sb, fill=(203, 213, 225), font=f_st_b, anchor="mm", align="center")
    y += 160

    if prize_note:
        f_pr = load_pill_font(30, True)
        d.rounded_rectangle([110, y, w - 110, y + 78], radius=20, fill=(56, 40, 12), outline=(212, 175, 55), width=4)
        d.text((w // 2, y + 39), f"🏆 PRIZE: {prize_note}", fill=(254, 240, 138), font=f_pr, anchor="mm")
        y += 102

    all_sp = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if all_sp:
        sp = all_sp[0]
        d.rounded_rectangle([110, y, w - 110, y + 104], radius=20, fill=(18, 24, 38), outline=(71, 85, 105), width=3)
        tx_x = w // 2
        if sp.get("logo"):
            try:
                slg = Image.open(io.BytesIO(base64.b64decode(sp["logo"]))).convert("RGBA")
                slg.thumbnail((80, 80), Image.LANCZOS)
                img.paste(slg, (140, y + (104 - slg.height) // 2), slg)
                tx_x = w // 2 + 30
            except Exception:
                pass
        f_sp_lbl, f_sp_nm = load_pill_font(19, True), load_pill_font(28, True)
        d.text((tx_x, y + 30), "OFFICIAL FIGHT NIGHT SPONSOR", fill=(229, 193, 88), font=f_sp_lbl, anchor="mm")
        d.text((tx_x, y + 68), sp.get("text") or league_code, fill=(255, 255, 255), font=f_sp_nm, anchor="mm")

    f_ft = load_pill_font(20, False)
    d.text((w // 2, h - 68), "100% Free-to-Play Skill Game • No Real-Money Gambling • Final Bell Predictor", fill=(100, 116, 139), font=f_ft, anchor="mm")

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()
def build_table_tent_png_bytes(league_code, invite_code, join_url, prize_note="", logo_b64="", spon_txt=""):
    w, h = 900, 1200
    img = Image.new("RGB", (w, h), (11, 14, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, w - 20, h - 20], outline=(212, 175, 55), width=6)
    d.rounded_rectangle([140, 48, w - 140, 98], radius=18, fill=(136, 19, 19), outline=(212, 175, 55), width=3)
    d.text((w // 2, 73), "SCAN TO PLAY FREE  •  FIGHT NIGHT PREDICTOR", fill=(254, 240, 138), font=load_pill_font(22, True), anchor="mm")

    badge_b64 = logo_b64 or get_default_brand_logo_b64()
    y = 122
    try:
        lg = Image.open(io.BytesIO(base64.b64decode(badge_b64))).convert("RGBA")
        lg.thumbnail((120, 120), Image.LANCZOS)
        img.paste(lg, ((w - lg.width) // 2, y), lg)
        y += lg.height + 16
    except Exception:
        pass

    d.text((w // 2, y), str(league_code or "FIGHT NIGHT").upper(), fill=(229, 193, 88), font=load_pill_font(46, True), anchor="mt")
    y += 62
    qr_raw = Image.open(io.BytesIO(generate_qr_png_bytes(join_url, badge_b64))).convert("RGBA").resize((460, 460), Image.NEAREST)
    qx = (w - 500) // 2
    d.rounded_rectangle([qx, y, qx + 500, y + 500], radius=26, fill=(255, 255, 255), outline=(212, 175, 55), width=5)
    img.paste(qr_raw, (qx + 20, y + 20), qr_raw)
    y += 522

    d.rounded_rectangle([130, y, w - 130, y + 66], radius=16, fill=(20, 26, 40), outline=(212, 175, 55), width=3)
    d.text((w // 2, y + 33), f"LEAGUE: {league_code}  |  CODE: {invite_code}", fill=(255, 255, 255), font=load_pill_font(28, True), anchor="mm")
    y += 84

    if prize_note:
        d.text((w // 2, y + 18), f"🏆 PRIZE: {prize_note}", fill=(254, 240, 138), font=load_pill_font(25, True), anchor="mm")
        y += 46
    if spon_txt:
        d.text((w // 2, y + 18), f"🤝 SPONSOR: {spon_txt}", fill=(203, 213, 225), font=load_pill_font(22, True), anchor="mm")

    d.text((w // 2, h - 42), "100% Free Skill Game • Watch Live Standings on the Venue TV", fill=(148, 163, 184), font=load_pill_font(19, False), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
