import streamlit as st

def inject_mobile_css():
    st.markdown(
        """
        <style>
        @import url('https://googleapis.com');

        html, body, [data-testid="stAppViewContainer"], .main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #06080d !important;
            overflow-x: hidden !important;
            max-width: 100vw !important;
        }
        .block-container,
        div[data-testid="stAppViewBlockContainer"] {
            padding-top: 0.55rem !important;
            padding-bottom: 3.5rem !important;
            padding-left: 0.65rem !important;
            padding-right: 0.65rem !important;
            max-width: 820px !important;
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

        /* Hero Banner */
        .hero-banner {
            display: flex;
            align-items: center;
            gap: 12px;
            background: linear-gradient(135deg, #0b0e14 0%, #151a26 60%, #26190d 100%);
            border: 1.5px solid rgba(212, 175, 55, 0.55);
            border-radius: 16px;
            padding: 11px 14px;
            margin-bottom: 9px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
            width: 100%;
            box-sizing: border-box;
        }
        .hero-logo {
            width: 52px;
            height: 52px;
            border-radius: 12px;
            object-fit: cover;
            flex-shrink: 0;
            border: 1px solid rgba(212, 175, 55, 0.4);
        }
        .hero-text h1 {
            font-family: 'Cinzel', serif !important;
            font-size: 18px !important;
            font-weight: 900 !important;
            color: #ffffff !important;
            margin: 0 !important;
            line-height: 1.15 !important;
            letter-spacing: 0.3px !important;
        }
        .hero-text h1 span {
            color: #e5c158 !important;
        }
        .hero-text p {
            font-size: 11px !important;
            color: #cbd5e1 !important;
            margin: 4px 0 0 0 !important;
            line-height: 1.3 !important;
        }

        /* 5-Tab Top Navigation Bar — Clean Pills, Zero Radio Circles */
        div[data-testid="stRadio"] {
            width: 100% !important;
            margin-bottom: 4px !important;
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
            border: 1px solid rgba(212, 175, 55, 0.42) !important;
            gap: 4px !important;
            box-sizing: border-box !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label {
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 9px 2px !important;
            margin: 0 !important;
            border-radius: 10px !important;
            border: 1px solid transparent !important;
            cursor: pointer !important;
            min-width: 0 !important;
            width: 100% !important;
            box-sizing: border-box !important;
            transition: all 0.15s ease !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label > *:not([data-testid="stMarkdownContainer"]) {
            display: none !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label [data-testid="stMarkdownContainer"] {
            width: 100% !important;
            text-align: center !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label p {
            font-size: 11.5px !important;
            font-weight: 800 !important;
            line-height: 1.2 !important;
            text-align: center !important;
            white-space: nowrap !important;
            color: #cbd5e1 !important;
            margin: 0 !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, #881313 0%, #450a0a 100%) !important;
            border: 1px solid #d4af37 !important;
            box-shadow: 0 2px 8px rgba(212, 175, 55, 0.25) !important;
        }
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p {
            color: #fde68a !important;
        }

        /* Red vs Blue Corner Split Card */
        .bout-split {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            align-items: center;
            gap: 8px;
            background: linear-gradient(90deg, rgba(127, 29, 29, 0.16) 0%, #0a0d13 42%, #0a0d13 58%, rgba(30, 58, 138, 0.16) 100%);
            border: 1px solid #1e2536;
            border-radius: 12px;
            padding: 10px;
            margin: 6px 0;
        }
        .corner-red { text-align: left; min-width: 0; }
        .corner-blue { text-align: right; min-width: 0; }
        .corner-tag-r { font-size: 10px; font-weight: 800; color: #f87171; text-transform: uppercase; letter-spacing: 0.4px; }
        .corner-tag-b { font-size: 10px; font-weight: 800; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.4px; }
        .fighter-name { font-size: 15px; font-weight: 800; color: #ffffff; line-height: 1.2; margin: 2px 0; word-break: break-word; }
        .fighter-meta { font-size: 11px; color: #94a3b8; font-weight: 600; }
        .vs-badge {
            background: #141926;
            color: #e5c158;
            font-weight: 900;
            font-size: 11px;
            padding: 4px 7px;
            border-radius: 8px;
            border: 1px solid rgba(212, 175, 55, 0.4);
        }

        /* Badges, Sponsors & Hall of Fame */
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

        /* Mobile Touch Targets */
        div[data-baseweb="button-group"] button {
            min-height: 44px !important;
            font-weight: 700 !important;
            border-radius: 10px !important;
        }
        div.stButton > button[kind="primary"] {
            min-height: 48px !important;
            font-weight: 800 !important;
            font-size: 15px !important;
            border-radius: 12px !important;
            box-shadow: 0 4px 14px rgba(185, 28, 28, 0.35) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
