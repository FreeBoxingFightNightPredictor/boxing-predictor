import streamlit as st

def inject_mobile_css():
    font_href = "https://googleapis.com" + "/css2?family=Cinzel:wght@700;900&family=Inter:wght@400;600;700;800;900&display=swap"
    st.markdown(f'<link rel="stylesheet" href="{font_href}">', unsafe_allow_html=True)
    st.markdown(
        """
        <style>
        html, body, [data-testid="stAppViewContainer"], .main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #06080d !important;
            overflow-x: hidden !important;
            max-width: 100vw !important;
        }
        .block-container,
        div[data-testid="stAppViewBlockContainer"] {
            padding-top: 0.45rem !important;
            padding-bottom: 3rem !important;
            padding-left: 0.6rem !important;
            padding-right: 0.6rem !important;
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

        /* Compact Hero Banner */
        .hero-banner {
            display: flex;
            align-items: center;
            gap: 10px;
            background: linear-gradient(135deg, #0b0e14 0%, #151a26 60%, #26190d 100%);
            border: 1.5px solid rgba(212, 175, 55, 0.55);
            border-radius: 14px;
            padding: 9px 12px;
            margin-bottom: 7px;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
            width: 100%;
            box-sizing: border-box;
        }
        .hero-logo {
            width: 46px;
            height: 46px;
            border-radius: 10px;
            object-fit: cover;
            flex-shrink: 0;
            border: 1px solid rgba(212, 175, 55, 0.4);
        }
        .hero-text h1 {
            font-family: 'Cinzel', serif !important;
            font-size: 16.5px !important;
            font-weight: 900 !important;
            color: #ffffff !important;
            margin: 0 !important;
            line-height: 1.15 !important;
        }
        .hero-text h1 span {
            color: #e5c158 !important;
        }
        .hero-text p {
            font-size: 10.5px !important;
            color: #cbd5e1 !important;
            margin: 3px 0 0 0 !important;
            line-height: 1.25 !important;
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
            padding: 9px 10px;
            margin: 5px 0;
        }
        .corner-red { text-align: left; min-width: 0; }
        .corner-blue { text-align: right; min-width: 0; }
        .corner-tag-r { font-size: 9.5px; font-weight: 800; color: #f87171; text-transform: uppercase; letter-spacing: 0.4px; }
        .corner-tag-b { font-size: 9.5px; font-weight: 800; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.4px; }
        .fighter-name { font-size: 14.5px; font-weight: 800; color: #ffffff; line-height: 1.2; margin: 2px 0; word-break: break-word; }
        .vs-badge {
            background: #141926;
            color: #e5c158;
            font-weight: 900;
            font-size: 10.5px;
            padding: 4px 6px;
            border-radius: 8px;
            border: 1px solid rgba(212, 175, 55, 0.4);
        }

        /* Badges, Sponsors & Hall of Fame */
        .badge-pill {
            display: inline-block;
            font-size: 10px;
            font-weight: 700;
            padding: 2px 7px;
            border-radius: 999px;
            margin-top: 2px;
        }
        .sponsor-card {
            display: flex;
            align-items: center;
            gap: 10px;
            background: linear-gradient(90deg, #0d1017, #1c1710);
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 12px;
            padding: 7px 11px;
            margin: 5px 0;
        }
        .hof-strip {
            background: #141824;
            border-left: 3px solid #d4af37;
            border-radius: 8px;
            padding: 5px 10px;
            font-size: 11.5px;
            color: #f3d98b;
            margin: 4px 0;
        }

        /* Compact Single-Row Nav & Pill Controls */
        div[data-baseweb="button-group"] {
            flex-wrap: wrap !important;
            gap: 3px !important;
        }
        div[data-baseweb="button-group"] button {
            min-height: 36px !important;
            padding: 4px 7px !important;
            font-size: 11.5px !important;
            font-weight: 700 !important;
            border-radius: 9px !important;
        }
        div.stButton > button[kind="primary"] {
            min-height: 46px !important;
            font-weight: 800 !important;
            font-size: 15px !important;
            border-radius: 12px !important;
            box-shadow: 0 4px 14px rgba(185, 28, 28, 0.35) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
