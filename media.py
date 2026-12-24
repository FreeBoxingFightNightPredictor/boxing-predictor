import os
import io
import json
import base64
import urllib.parse
import qrcode
from PIL import Image, ImageDraw, ImageFont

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
    sz = 1080
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Championship obsidian & gold badge frame
    d.rounded_rectangle([24, 24, sz - 24, sz - 24], radius=210, fill=(13, 17, 26), outline=(212, 175, 55), width=28)
    d.rounded_rectangle([68, 68, sz - 68, sz - 68], radius=170, fill=(22, 18, 28), outline=(146, 114, 34), width=10)
    d.pieslice([96, 96, sz - 96, sz - 80], start=180, end=360, fill=(115, 22, 28))
    d.rectangle([96, 785, sz - 96, 818], fill=(212, 175, 55))

    # Smartly dressed boxing official (left) — head, hair & tuxedo torso
    d.ellipse([245, 195, 425, 375], fill=(245, 208, 178), outline=(212, 175, 55), width=6)
    d.pieslice([245, 185, 425, 330], start=180, end=360, fill=(24, 28, 38))
    d.polygon([(140, 785), (185, 415), (485, 415), (530, 785)], fill=(15, 20, 30), outline=(212, 175, 55))
    # Crisp white dress shirt V-front & red bow tie
    d.polygon([(275, 415), (395, 415), (335, 620)], fill=(248, 250, 252))
    d.polygon([(295, 426), (335, 444), (295, 462)], fill=(220, 38, 38))
    d.polygon([(375, 426), (335, 444), (375, 462)], fill=(220, 38, 38))
    d.ellipse([323, 432, 347, 456], fill=(254, 240, 138))
    # Official's suit sleeve, white shirt cuff & hand holding mallet
    d.line([(445, 495), (565, 420)], fill=(15, 20, 30), width=56)
    d.line([(445, 495), (565, 420)], fill=(212, 175, 55), width=6)
    d.ellipse([545, 392, 595, 442], fill=(248, 250, 252))
    d.ellipse([565, 382, 615, 432], fill=(245, 208, 178))

    # Wooden striker mallet hitting the brass bell
    d.line([(590, 405), (675, 515)], fill=(243, 217, 139), width=22)
    d.rounded_rectangle([645, 485, 705, 560], radius=14, fill=(146, 64, 14), outline=(254, 240, 138), width=8)

    # Brass ringside bell on wooden plinth (right)
    d.rounded_rectangle([655, 730, 945, 785], radius=16, fill=(120, 88, 22), outline=(229, 193, 88), width=8)
    d.pieslice([685, 475, 915, 710], start=180, end=360, fill=(212, 175, 55), outline=(254, 240, 138), width=10)
    d.polygon([(685, 592), (915, 592), (940, 695), (660, 695)], fill=(192, 152, 38))
    d.rounded_rectangle([648, 685, 952, 730], radius=20, fill=(243, 217, 139), outline=(146, 114, 34), width=8)

    # Impact spark & sound waves
    d.ellipse([685, 515, 730, 560], fill=(255, 255, 255))
    d.arc([805, 330, 1005, 530], start=280, end=352, fill=(254, 240, 138), width=16)

    f_fb = load_pill_font(94, True)
    d.text((sz // 2, 898), "FINAL BELL", fill=(254, 240, 138), font=f_fb, anchor="mm")

    out = img.resize((300, 300), Image.LANCZOS)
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
    return f"https://whatsapp.com{urllib.parse.quote(str(text_msg or ''), safe='')}"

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
