import os
import io
import json
import base64
import urllib.parse
import streamlit as st
import qrcode
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors


def _load_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _round_paste(base_img, overlay_rgba, pos, radius=14):
    w, h = overlay_rgba.size
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    base_img.paste(overlay_rgba, pos, mask)


def build_whatsapp_url(message_text):
    return f"https://whatsapp.com{urllib.parse.quote(message_text)}"


@st.cache_data(show_spinner=False)
def get_default_brand_logo_b64():
    S = 1024
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer Championship Gold Rim & Deep Midnight Badge
    d.rounded_rectangle([24, 24, S - 24, S - 24], radius=220, fill=(10, 14, 24, 255), outline=(212, 175, 55, 255), width=28)
    d.rounded_rectangle([68, 68, S - 68, S - 68], radius=186, outline=(160, 125, 35, 160), width=6)

    # Subtle Boxing Ring Ropes in Background (Alpha-Composited)
    overlay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ropes = [(300, (185, 28, 28, 70)), (440, (226, 232, 240, 50)), (580, (29, 78, 216, 70))]
    for ry, rcol in ropes:
        od.line([(84, ry), (S - 84, ry)], fill=rcol, width=10)

    # Soft Alpha-Blended Warm Spotlight Glow Behind Bell
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gld = ImageDraw.Draw(glow)
    for r in range(310, 10, -10):
        alpha = int(14 * (1 - r / 310))
        gld.ellipse([564 - r, 460 - r, 564 + r, 460 + r], fill=(229, 193, 88, alpha))
    img = Image.alpha_composite(img, overlay)
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    # Rich Mahogany Wooden Base with Bevel
    d.rounded_rectangle([176, 792, 848, 864], radius=18, fill=(112, 58, 28, 255), outline=(58, 28, 12, 255), width=8)
    d.rounded_rectangle([188, 800, 836, 822], radius=8, fill=(168, 96, 52, 255))

    # Brushed Steel Chrome L-Bracket Stand
    d.rounded_rectangle([234, 192, 288, 796], radius=12, fill=(148, 160, 178, 255), outline=(55, 65, 81, 255), width=6)
    d.rectangle([246, 200, 264, 788], fill=(236, 242, 250, 255))
    d.rounded_rectangle([226, 184, 656, 238], radius=26, fill=(158, 170, 188, 255), outline=(55, 65, 81, 255), width=6)
    d.rectangle([238, 194, 644, 212], fill=(244, 248, 255, 255))
    d.ellipse([242, 198, 276, 232], fill=(75, 85, 99, 255), outline=(226, 232, 240, 255), width=4)

    # Heavy Steel Mounting Shackle & Brass Crown Loop
    d.rounded_rectangle([534, 172, 594, 278], radius=22, outline=(195, 206, 222, 255), width=16)
    d.rounded_rectangle([534, 172, 594, 278], radius=22, outline=(71, 85, 105, 255), width=4)
    d.rounded_rectangle([524, 246, 604, 266], radius=6, fill=(148, 163, 184, 255), outline=(55, 65, 81, 255), width=4)
    d.ellipse([540, 258, 588, 304], outline=(184, 134, 11, 255), width=12)

    # Smooth Gradient Flared Brass Bell
    bell_mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(bell_mask)
    md.rounded_rectangle([488, 296, 640, 336], radius=20, fill=255)
    for y in range(320, 544):
        t = (y - 320) / 224.0
        half_w = int(74 + (t ** 1.65) * 102)
        md.line([(564 - half_w, y), (564 + half_w, y)], fill=255)
    md.rounded_rectangle([380, 530, 748, 566], radius=18, fill=255)

    bell_grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(bell_grad)
    for x in range(380, 749):
        nx = (x - 380) / 368.0
        spec = max(0.0, 1.0 - abs(nx - 0.36) * 3.4) ** 2
        rim_shade = 0.62 + 0.38 * (1.0 - abs(nx - 0.45) * 1.6)
        r = int(min(255, 195 * rim_shade + 65 * spec))
        g = int(min(255, 148 * rim_shade + 85 * spec))
        b = int(min(255, 38 * rim_shade + 115 * spec))
        gd.line([(x, 290), (x, 570)], fill=(r, g, b, 255))

    # Engraved Bell Grooves & Rim Shadow
    gd.line([(472, 424), (656, 424)], fill=(125, 88, 16, 190), width=6)
    gd.line([(386, 532), (742, 532)], fill=(125, 88, 16, 210), width=6)
    img.paste(bell_grad, (0, 0), bell_mask)

    # Alternating Metal Clapper Chain Links
    for idx, cy in enumerate(range(572, 782, 26)):
        if idx % 2 == 0:
            d.rounded_rectangle([553, cy, 575, cy + 30], radius=10, outline=(218, 226, 238, 255), width=6)
        else:
            d.line([(564, cy + 4), (564, cy + 26)], fill=(148, 163, 184, 255), width=8)

    # Timekeeper's Wooden Mallet with Wrapped Grip
    d.rounded_rectangle([396, 748, 772, 776], radius=10, fill=(162, 96, 48, 255), outline=(74, 40, 18, 255), width=4)
    d.rounded_rectangle([652, 744, 776, 780], radius=10, fill=(38, 28, 22, 255))
    for gx in range(664, 766, 16):
        d.line([(gx, 746), (gx, 778)], fill=(72, 54, 42, 255), width=4)
    d.rounded_rectangle([368, 722, 424, 792], radius=14, fill=(222, 186, 138, 255), outline=(105, 76, 42, 255), width=6)
    d.line([(376, 734), (416, 734)], fill=(246, 222, 186, 255), width=5)

    im_out = img.resize((256, 256), Image.LANCZOS)
    buf = io.BytesIO()
    im_out.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def encode_logo_to_b64(uploaded_file, max_px=240):
    if uploaded_file is None:
        return ""
    try:
        im = Image.open(uploaded_file).convert("RGBA")
        im.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""


def pack_league_branding(prize="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None, hof_txt=""):
    payload = {
        "p": str(prize or "").strip(),
        "l": str(logo_b64 or "").strip(),
        "s": str(spon_txt or "").strip(),
        "sl": str(slogo_b64 or "").strip(),
        "ex": extra_sponsors or [],
        "h": str(hof_txt or "").strip(),
    }
    if not any(payload.values()):
        return ""
    return "BRANDJSON:" + json.dumps(payload, separators=(",", ":"))


def unpack_league_branding(raw_val):
    s = str(raw_val or "").strip()
    if not s:
        return "", "", "", "", [], ""
    if s.startswith("BRANDJSON:"):
        try:
            d = json.loads(s[len("BRANDJSON:"):])
            return (
                d.get("p", ""),
                d.get("l", ""),
                d.get("s", ""),
                d.get("sl", ""),
                d.get("ex") or [],
                d.get("h", ""),
            )
        except Exception:
            return s, "", "", "", [], ""
    return s, "", "", "", [], ""


def get_all_sponsors(spon_txt="", slogo_b64="", extra_sponsors=None):
    out = []
    if str(spon_txt or "").strip() or str(slogo_b64 or "").strip():
        out.append({"text": str(spon_txt or "").strip(), "logo": str(slogo_b64 or "").strip()})
    for item in extra_sponsors or []:
        if isinstance(item, dict) and (item.get("text") or item.get("logo")):
            out.append({"text": str(item.get("text") or "").strip(), "logo": str(item.get("logo") or "").strip()})
    return out
def render_league_branding(league_name, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None, hof_txt=""):
    use_logo = logo_b64 or get_default_brand_logo_b64()
    logo_html = (
        f"<img src='data:image/png;base64,{use_logo}' "
        f"style='height:44px;width:44px;border-radius:10px;object-fit:contain;border:1px solid #d4af37;background:#090c12;padding:2px;flex-shrink:0;'/>"
    )
    prize_html = f"<div style='font-size:11px;font-weight:800;color:#e5c158;'>{prize_note}</div>" if prize_note else ""
    hof_html = f"<div style='font-size:10.5px;color:#cbd5e1;margin-top:2px;'>🏅 <strong>Hall of Fame:</strong> {hof_txt}</div>" if hof_txt else ""

    st.markdown(
        f"<div style='display:flex;align-items:center;gap:11px;background:linear-gradient(90deg,#121622 0%,#26180d 100%);"
        f"border:1px solid rgba(212,175,55,0.45);border-radius:12px;padding:8px 12px;margin:4px 0 6px 0;'>"
        f"{logo_html}<div style='min-width:0;flex:1;'>{prize_html}"
        f"<div style='font-size:14px;font-weight:900;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>🥊 {league_name}</div>"
        f"{hof_html}</div></div>",
        unsafe_allow_html=True,
    )

    sponsors = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    for sp in sponsors:
        sp_img = (
            f"<img src='data:image/png;base64,{sp['logo']}' "
            f"style='height:28px;width:28px;border-radius:6px;object-fit:contain;background:#090c12;padding:2px;flex-shrink:0;'/>"
            if sp.get("logo")
            else ""
        )
        sp_lbl = sp.get("text") or "Official Show Partner"
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:9px;background:linear-gradient(90deg,#111622 0%,#1d170d 100%);"
            f"border:1px solid rgba(212,175,55,0.4);border-radius:9px;padding:5px 10px;margin-bottom:6px;'>"
            f"{sp_img}<div style='font-size:11.5px;color:#fff;'><span style='color:#e5c158;font-weight:800;'>🤝 OFFICIAL SPONSOR:</span> {sp_lbl}</div></div>",
            unsafe_allow_html=True,
        )


def generate_qr_png_bytes(url_text, logo_b64=""):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=2)
    qr.add_data(url_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0a0d14", back_color="#ffffff").convert("RGBA")

    use_logo = logo_b64 or get_default_brand_logo_b64()
    if use_logo:
        try:
            badge = Image.open(io.BytesIO(base64.b64decode(use_logo))).convert("RGBA")
            w, h = img.size
            bsz = int(w * 0.26)
            badge = badge.resize((bsz, bsz), Image.LANCZOS)
            pad = max(4, int(bsz * 0.08))
            box = Image.new("RGBA", (bsz + pad * 2, bsz + pad * 2), (255, 255, 255, 255))
            box.paste(badge, (pad, pad), badge)
            img.paste(box, ((w - box.width) // 2, (h - box.height) // 2), box)
        except Exception:
            pass

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def build_table_tent_png_bytes(league_name, invite_code, join_url, prize_note="", logo_b64="", spon_txt=""):
    W, H = 900, 1240
    img = Image.new("RGB", (W, H), (10, 13, 20))
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 20], outline=(212, 175, 55), width=6)
    d.rectangle([20, 20, W - 20, 210], fill=(20, 25, 38))

    f_title = _load_font(44, bold=True)
    f_sub = _load_font(24, bold=True)
    f_body = _load_font(22, bold=False)
    f_code = _load_font(30, bold=True)

    use_logo = logo_b64 or get_default_brand_logo_b64()
    if use_logo:
        try:
            lg = Image.open(io.BytesIO(base64.b64decode(use_logo))).convert("RGBA").resize((130, 130), Image.LANCZOS)
            _round_paste(img, lg, (55, 50), radius=18)
        except Exception:
            pass

    d.text((215, 58), str(league_name)[:22], fill=(229, 193, 88), font=f_title)
    sub_line = prize_note[:38] if prize_note else "OFFICIAL FIGHT NIGHT PROGRAMME"
    d.text((215, 118), sub_line, fill=(255, 255, 255), font=f_sub)

    qr_bytes = generate_qr_png_bytes(join_url, use_logo)
    qr_im = Image.open(io.BytesIO(qr_bytes)).convert("RGB").resize((520, 520), Image.NEAREST)
    d.rounded_rectangle([175, 265, 725, 815], radius=24, fill=(255, 255, 255), outline=(212, 175, 55), width=5)
    img.paste(qr_im, (190, 280))

    d.text((195, 855), "SCAN WITH PHONE CAMERA", fill=(229, 193, 88), font=f_code)
    d.text((170, 905), "Live Bout Order • Results • Predictor", fill=(203, 213, 225), font=f_body)

    if invite_code and invite_code != "SCAN-CARD":
        d.rounded_rectangle([180, 965, 720, 1035], radius=14, fill=(24, 30, 46), outline=(212, 175, 55), width=2)
        d.text((225, 984), f"INVITE CODE: {invite_code}", fill=(255, 255, 255), font=f_sub)

    if spon_txt:
        d.rounded_rectangle([60, 1085, W - 60, 1175], radius=14, fill=(26, 21, 13), outline=(180, 140, 45), width=2)
        d.text((95, 1116), f"🤝 SPONSOR: {spon_txt[:42]}", fill=(243, 217, 139), font=f_body)
    else:
        d.text((255, 1118), "Powered by Final Bell Boxing", fill=(148, 163, 184), font=f_body)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
def build_qr_flyer_pdf_bytes(league_name, invite_code, join_url, prize_note="", logo_b64="", spon_txt="", slogo_b64="", extra_sponsors=None):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4

    # Dark Midnight Poster Background & Championship Gold Border
    c.setFillColor(colors.HexColor("#0a0d14"))
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#d4af37"))
    c.setLineWidth(4)
    c.roundRect(24, 24, W - 48, H - 48, 18, fill=0, stroke=1)

    # Top Header Banner
    c.setFillColor(colors.HexColor("#141926"))
    c.roundRect(42, H - 155, W - 84, 115, 14, fill=1, stroke=0)

    use_logo = logo_b64 or get_default_brand_logo_b64()
    if use_logo:
        try:
            lg_reader = ImageReader(io.BytesIO(base64.b64decode(use_logo)))
            c.drawImage(lg_reader, 58, H - 142, width=88, height=88, mask="auto")
        except Exception:
            pass

    c.setFillColor(colors.HexColor("#e5c158"))
    c.setFont("Helvetica-Bold", 26)
    c.drawString(162, H - 88, str(league_name)[:26])

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 13)
    sub_hdr = prize_note[:54] if prize_note else "OFFICIAL FIGHT NIGHT RUNNING ORDER & PREDICTOR"
    c.drawString(162, H - 114, sub_hdr)

    c.setFillColor(colors.HexColor("#94a3b8"))
    c.setFont("Helvetica", 11)
    c.drawString(162, H - 134, "Scan below with your phone camera — no app download required")

    # Center QR Code Card
    qr_size = 310
    qr_x = (W - qr_size) / 2
    qr_y = H - 515
    c.setFillColor(colors.white)
    c.setStrokeColor(colors.HexColor("#d4af37"))
    c.setLineWidth(3)
    c.roundRect(qr_x - 16, qr_y - 16, qr_size + 32, qr_size + 32, 18, fill=1, stroke=1)

    qr_bytes = generate_qr_png_bytes(join_url, use_logo)
    c.drawImage(ImageReader(io.BytesIO(qr_bytes)), qr_x, qr_y, width=qr_size, height=qr_size)

    # Instructions & Optional Invite Code
    c.setFillColor(colors.HexColor("#e5c158"))
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(W / 2, qr_y - 52, "SCAN FOR LIVE BOUT ORDER & RESULTS")

    c.setFillColor(colors.HexColor("#cbd5e1"))
    c.setFont("Helvetica", 13)
    c.drawCentredString(W / 2, qr_y - 76, "Main Event pinned at the top • Live ringside updates • Free fight picks")

    if invite_code and invite_code != "SCAN-CARD":
        c.setFillColor(colors.HexColor("#181e2e"))
        c.setStrokeColor(colors.HexColor("#d4af37"))
        c.setLineWidth(1.5)
        c.roundRect(130, qr_y - 125, W - 260, 34, 8, fill=1, stroke=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(W / 2, qr_y - 113, f"LEAGUE INVITE CODE: {invite_code}")

    # Sponsor Footer Box
    sponsors = get_all_sponsors(spon_txt, slogo_b64, extra_sponsors)
    if sponsors:
        sp = sponsors[0]
        c.setFillColor(colors.HexColor("#1a150d"))
        c.setStrokeColor(colors.HexColor("#b48c2d"))
        c.setLineWidth(1.5)
        c.roundRect(48, 56, W - 96, 68, 12, fill=1, stroke=1)
        tx_x = 68
        if sp.get("logo"):
            try:
                sp_reader = ImageReader(io.BytesIO(base64.b64decode(sp["logo"])))
                c.drawImage(sp_reader, 62, 66, width=48, height=48, mask="auto")
                tx_x = 122
            except Exception:
                pass
        c.setFillColor(colors.HexColor("#e5c158"))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(tx_x, 102, "OFFICIAL SHOW SPONSOR")
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(tx_x, 80, (sp.get("text") or league_name)[:55])
    else:
        c.setFillColor(colors.HexColor("#94a3b8"))
        c.setFont("Helvetica", 11)
        c.drawCentredString(W / 2, 54, "Powered by Final Bell • uk-boxing-predictor.streamlit.app")

    c.showPage()
    c.save()
    return buf.getvalue()
