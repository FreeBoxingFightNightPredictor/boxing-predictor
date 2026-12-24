import streamlit as st

def inject_mobile_css():
    st.markdown(
        """
        <style>
        @import url('https://googleapis.com');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .block-container {
            padding-top: 0.7rem !important;
            padding-bottom: 2.2rem !important;
            max-width: 960px !important;
        }

        /* Hide Streamlit Top-Right Toolbar & Header Chrome */
        header[data-testid="stHeader"],
        div[data-testid="stToolbar"],
        div[data-testid="stDecoration"],
        div[data-testid="stStatusWidget"],
        [data-testid="stAppDeployButton"],
        #MainMenu {
            display: none !important;
            visibility: hidden !important;
        }

        /* Hero Banner */
        .hero-banner {
            display: flex;
            align-items: center;
            gap: 12px;
            background: linear-gradient(135deg, #0d111a 0%, #1c150c 55%, #261010 100%);
            border: 1.5px solid rgba(212, 175, 55, 0.55);
            border-radius: 14px;
            padding: 9px 14px;
            margin-bottom: 8px;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
        }
        .hero-logo {
            width: 46px;
            height: 46px;
            object-fit: contain;
            border-radius: 10px;
            background: #080a0f;
            padding: 3px;
            border: 1px solid rgba(212, 175, 55, 0.6);
            flex-shrink: 0;
        }
        .hero-text h1 {
            font-family: 'Cinzel', serif;
            font-size: 18.5px;
            font-weight: 900;
            color: #f8fafc;
            margin: 0;
            line-height: 1.15;
            letter-spacing: 0.5px;
        }
        .hero-text h1 span {
            color: #e5c158;
        }
        .hero-text p {
            margin: 3px 0 0 0;
            font-size: 11px;
            color: #cbd5e1;
            line-height: 1.25;
        }

        /* Full-Width Uniform Segmented Controls & Tabs */
        div[data-testid="stButtonGroup"],
        div[data-testid="stButtonGroup"] > div,
        div[data-testid="stSegmentedControl"],
        div[data-testid="stSegmentedControl"] > div,
        div[data-baseweb="button-group"] {
            width: 100% !important;
            display: flex !important;
            gap: 6px !important;
            background: transparent !important;
            border: none !important;
        }
        div[data-testid="stButtonGroup"] button,
        div[data-testid="stSegmentedControl"] button,
        div[data-baseweb="button-group"] button {
            flex: 1 1 0% !important;
            width: 100% !important;
            min-width: 0 !important;
            justify-content: center !important;
            background: #0f131d !important;
            color: #cbd5e1 !important;
            border: 1px solid #232a3b !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            padding: 8px 6px !important;
            min-height: 40px !important;
        }
        div[data-testid="stButtonGroup"] button[aria-checked="true"],
        div[data-testid="stButtonGroup"] button[aria-pressed="true"],
        div[data-testid="stSegmentedControl"] button[aria-checked="true"],
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
        div[data-baseweb="button-group"] button[aria-checked="true"],
        div[data-baseweb="button-group"] button[aria-pressed="true"] {
            background: linear-gradient(90deg, #2b210e 0%, #3d2e12 100%) !important;
            color: #f3d98b !important;
            border: 1.5px solid #d4af37 !important;
            font-weight: 800 !important;
        }

        /* Split Fighter Card */
        .bout-split {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            align-items: center;
            gap: 8px;
            background: #090c12;
            border: 1px solid #1e2536;
            border-radius: 12px;
            padding: 10px 10px;
            margin: 4px 0 8px 0;
        }
        .corner-red {
            text-align: left;
            border-left: 3px solid #dc2626;
            padding-left: 8px;
            min-width: 0;
        }
        .corner-blue {
            text-align: right;
            border-right: 3px solid #2563eb;
            padding-right: 8px;
            min-width: 0;
        }
        .corner-tag-r {
            font-size: 9.5px;
            font-weight: 800;
            color: #f87171;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }
        .corner-tag-b {
            font-size: 9.5px;
            font-weight: 800;
            color: #60a5fa;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }
        .fighter-name {
            font-size: 14.5px;
            font-weight: 900;
            color: #ffffff;
            line-height: 1.2;
            margin-top: 2px;
            word-break: break-word;
        }
        .vs-badge {
            background: #161b26;
            color: #e5c158;
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 8px;
            padding: 4px 7px;
            font-size: 11px;
            font-weight: 900;
            letter-spacing: 0.5px;
        }

        /* Pills, Sponsors & Hall of Fame */
        .badge-pill {
            display: inline-block;
            font-size: 10px;
            font-weight: 800;
            padding: 2px 7px;
            border-radius: 6px;
            letter-spacing: 0.3px;
        }
        .sponsor-card {
            display: flex;
            align-items: center;
            gap: 10px;
            background: linear-gradient(90deg, #111622 0%, #1d170d 100%);
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 10px;
            padding: 7px 11px;
            margin-bottom: 8px;
        }
        .hof-strip {
            background: #14110a;
            border: 1px solid rgba(212, 175, 55, 0.4);
            border-radius: 9px;
            padding: 6px 10px;
            font-size: 11.5px;
            color: #fde68a;
            margin-bottom: 6px;
        }

        /* Touch-Friendly Buttons */
        button[kind="primary"], button[kind="secondary"] {
            border-radius: 10px !important;
            font-weight: 800 !important;
            min-height: 40px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
