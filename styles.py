import streamlit as st

def inject_mobile_css():
    st.markdown(
        """
        <style>
        @import url('https://googleapis.com');

        html, body, [data-testid="stAppViewContainer"], .main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            overflow-x: hidden !important;
            max-width: 100vw !important;
        }
        .block-container,
        div[data-testid="stAppViewBlockContainer"] {
            padding-top: 0.65rem !important;
            padding-bottom: 3rem !important;
            padding-left: 0.65rem !important;
            padding-right: 0.65rem !important;
            max-width: 860px !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }
        header[data-testid="stHeader"],
        div[data-testid="stToolbar"],
        div[data-testid="stDecoration"],
        #MainMenu {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
        }
        .hero-banner {
            display: flex;
            align-items: center;
            gap: 10px;
            background: linear-gradient(135deg, #0b0e14 0%, #151a26 65%, #26190d 100%);
            border: 1.5px solid rgba(212, 175, 55, 0.55);
            border-radius: 16px;
            padding: 10px 12px;
            margin-bottom: 10px;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
            width: 100%;
            box-sizing: border-box;
        }
        .hero-logo {
            width: 50px;
            height: 50px;
            border-radius: 12px;
            object-fit: cover;
            flex-shrink: 0;
        }
        .hero-text h1 {
            font-family: 'Cinzel', serif !important;
            font-size: 18px !important;
            font-weight: 900 !important;
            color: #ffffff !important;
            margin: 0 !important;
            line-height: 1.15 !important;
        }
        .hero-text h1 span {
            color: #e5c158 !important;
        }
        .hero-text p {
            font-size: 11px !important;
            color: #cbd5e1 !important;
            margin: 4px 0 0 0 !important;
        }
        /* Top 5-Tab Nav Bar — Full Width, Zero Dots, No Overflow */
        div[data-testid="stRadio"] {
            width: 100% !important;
        }
        div[data-testid="stRadio"] > label {
            display: none !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] {
            display: grid !important;
            grid-template-columns: repeat(5, minmax(0, 1fr)) !important;
            width: 100% !important;
            background: #0b0e14 !important;
            padding: 4px !important;
            border-radius: 14px !important;
            border: 1px solid rgba(212, 175, 55, 0.4) !important;
            gap: 3px !important;
            box-sizing: border-box !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label {
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 8px 2px !important;
            margin: 0 !important;
            border-radius: 10px !important;
            border: 1px solid transparent !important;
            cursor: pointer !important;
            min-width: 0 !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }
        div[data-testid="stRadio"] input[type="radio"],
        div[data-testid="stRadio"] input[type="radio"] + div,
        div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child:not(:last-child) {
            display: none !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label p {
            font-size: 11.5px !important;
            font-weight: 700 !important;
            line-height: 1.2 !important;
            text-align: center !important;
            white-space: nowrap !important;
            margin: 0 !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, #7f1d1d 0%, #450a0a 100%) !important;
            border: 1px solid #d4af37 !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p {
            color: #fde68a !important;
        }
        /* Fight Cards */
        .bout-split {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            align-items: center;
            gap: 6px;
            background: #0a0d13;
            border: 1px solid #1e2536;
            border-radius: 12px;
            padding: 9px;
            margin: 6px 0;
        }
        .corner-red { text-align: left; min-width: 0; }
        .corner-blue { text-align: right; min-width: 0; }
        .corner-tag-r { font-size: 10px; font-weight: 800; color: #f87171; text-transform: uppercase; }
        .corner-tag-b { font-size: 10px; font-weight: 800; color: #60a5fa; text-transform: uppercase; }
        .fighter-name { font-size: 14.5px; font-weight: 800; color: #ffffff; line-height: 1.2; margin: 2px 0; word-break: break-word; }
        .fighter-meta { font-size: 11px; color: #94a3b8; font-weight: 600; }
        .vs-badge {
            background: #181e2c;
            color: #e5c158;
            font-weight: 900;
            font-size: 11px;
            padding: 4px 6px;
            border-radius: 8px;
            border: 1px solid rgba(212, 175, 55, 0.35);
        }
        .badge-pill {
            display: inline-block;
            font-size: 10.5px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
            margin-top: 3px;
        }
        .sponsor-card {
            display: flex;
            align-items: center;
            gap: 10px;
            background: linear-gradient(90deg, #0d1017, #1c1710);
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 12px;
            padding: 8px 12px;
            margin: 6px 0;
        }
        .hof-strip {
            background: #141824;
            border-left: 3px solid #d4af37;
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 12px;
            color: #f3d98b;
            margin: 5px 0;
        }
        div[data-baseweb="button-group"] button {
            min-height: 42px !important;
            font-weight: 700 !important;
        }
        div.stButton > button[kind="primary"] {
            min-height: 46px !important;
            font-weight: 800 !important;
            border-radius: 12px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
