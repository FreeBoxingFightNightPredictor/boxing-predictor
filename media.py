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

def _render_vector_logo_png():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Wedge, Polygon, Circle, Arc

    fig, ax = plt.subplots(figsize=(4, 4), dpi=180)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((4, 4), 92, 92, boxstyle="round,pad=0,rounding_size=20", facecolor="#0d111a", edgecolor="#d4af37", linewidth=4.5))
    ax.add_patch(FancyBboxPatch((9, 9), 82, 82, boxstyle="round,pad=0,rounding_size=16", facecolor="#171016", edgecolor="#8c6d23", linewidth=1.5))
    ax.add_patch(Wedge((50, 26), 38, 0, 180, facecolor="#7f1d1d", alpha=0.85))
    ax.plot([12, 88], [24, 24], color="#d4af37", linewidth=3)
    ax.add_patch(FancyBboxPatch((53, 25), 32, 5, boxstyle="round,pad=0,rounding_size=1.5", facecolor="#785a18", edgecolor="#e5c158", linewidth=1))
    ax.add_patch(Wedge((69, 44), 13.5, 0, 180, facecolor="#d4af37", edgecolor="#fef08a", linewidth=1.5))
    ax.add_patch(Polygon([[55.5, 44], [82.5, 44], [85, 31], [53, 31]], closed=True, facecolor="#b89228", edgecolor="#fef08a", linewidth=1.2))
    ax.add_patch(FancyBboxPatch((51, 29.5), 36, 3.5, boxstyle="round,pad=0,rounding_size=1.5", facecolor="#f3d98b", edgecolor="#8c6d23", linewidth=1))
    ax.add_patch(Arc((69, 44), 19, 19, angle=0, theta1=105, theta2=165, color="#fffbeb", linewidth=2.5, capstyle="round"))
    ax.add_patch(Circle((69, 60), 2.5, facecolor="#f3d98b", edgecolor="#8c6d23", linewidth=1))

    ax.plot([26, 48], [62, 47], color="#f3d98b", linewidth=3.5, solid_capstyle="round")
    ax.add_patch(FancyBboxPatch((44, 42), 6, 10, boxstyle="round,pad=0,rounding_size=1.5", facecolor="#92400e", edgecolor="#fde68a", linewidth=1.2))
    ax.add_patch(FancyBboxPatch((13, 55), 16, 14, boxstyle="round,pad=0,rounding_size=5", facecolor="#dc2626", edgecolor="#fef08a", linewidth=1.5))
    ax.add_patch(FancyBboxPatch((11, 51), 10, 6, boxstyle="round,pad=0,rounding_size=1.5", facecolor="#991b1b", edgecolor="#d4af37", linewidth=1.2))

    ax.add_patch(Circle((52, 47), 3.2, facecolor="#ffffff", alpha=0.95))
    ax.add_patch(Arc((72, 52), 26, 26, angle=0, theta1=15, theta2=75, color="#fef08a", linewidth=2.4, capstyle="round"))
    ax.add_patch(Arc((72, 52), 34, 34, angle=0, theta1=10, theta2=80, color="#d4af37", linewidth=1.8, capstyle="round"))
    ax.text(50, 14.5, "FINAL BELL", color="#fef08a", fontsize=11.5, fontweight="bold", ha="center", va="center", family="sans-serif")

    buf = io.BytesIO()
    plt.savefig(buf, format="PNG", bbox_inches="tight", pad_inches=0.02, transparent=True)
    plt.close(fig)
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
    try:
        return base64.b64encode(_render_vector_logo_png()).decode("ascii")
    except Exception:
        img = Image.new("RGBA", (360, 360), (13, 17, 26, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")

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
