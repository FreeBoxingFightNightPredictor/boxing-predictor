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
            padding-bottom: 3rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            max-width: 860px !important;
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
            height: 2rem !important;
        }

        /* Hero Banner */
        .hero-banner {
            display: flex;
            align-items: center;
            gap: 12px;
            background: linear-gradient(135deg, #0b0e14 0%, #151a26 65%, #26190d 100%);
            border: 1.5px solid rgba(212, 175, 55, 0.55);
            border-radius: 16px;
            padding: 12px 14px;
            margin-bottom: 10px;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
        }
        .hero-logo {
            width: 56px;
            height: 56px;
            border-radius: 12px;
            object-fit: cover;
            flex-shrink: 0;
        }
        .hero-text h1 {
            font-family: 'Cinzel', serif !important;
            font-size: 19px !important;
            font-weight: 900 !important;
            color: #ffffff !important;
            margin: 0 !important;
            line-height: 1.15 !important;
        }
        .hero-text h1 span {
            color: #e5c158 !important;
        }
        .hero-text p {
            font-size: 11.5px !important;
            color: #cbd5e1 !important;
            margin: 4px 0 0 0 !important;
        }
        ```
        ,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        /* 5-Column Top Navigation Bar (Hides Radio Dots) */
        div[data-testid="stRadio"] > div {
            display: grid !important;
            grid-template-columns: repeat(5, 1fr) !important;
            background: #0b0e14 !important;
            padding: 4px !important;
            border-radius: 14px !important;
            border: 1px solid rgba(212, 175, 55, 0.4) !important;
            gap: 3px !important;
        }
        div[data-testid="stRadio"] label {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 7px 2px !important;
            margin: 0 !important;
            border-radius: 10px !important;
            border: 1px solid transparent !important;
            cursor: pointer !important;
            min-height: 44px !important;
        }
        div[data-testid="stRadio"] label > div:first-child {
            display: none !important;
        }
        div[data-testid="stRadio"] label p {
            font-size: 11.5px !important;
            font-weight: 700 !important;
            line-height: 1.2 !important;
            text-align: center !important;
            white-space: nowrap !important;
            margin: 0 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            background: linear-gradient(135deg, #7f1d1d 0%, #450a0a 100%) !important;
            border: 1px solid #d4af37 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) p {
            color: #fde68a !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        /* Red vs Blue Corner Split Card */
        .bout-split {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            align-items: center;
            gap: 8px;
            background: #0a0d13;
            border: 1px solid #1e2536;
            border-radius: 12px;
            padding: 10px;
            margin: 6px 0;
        }
        .corner-red { text-align: left; }
        .corner-blue { text-align: right; }
        .corner-tag-r { font-size: 10px; font-weight: 800; color: #f87171; text-transform: uppercase; }
        .corner-tag-b { font-size: 10px; font-weight: 800; color: #60a5fa; text-transform: uppercase; }
        .fighter-name { font-size: 15px; font-weight: 800; color: #ffffff; line-height: 1.2; margin: 2px 0; }
        .fighter-meta { font-size: 11px; color: #94a3b8; font-weight: 600; }
        .vs-badge {
            background: #181e2c;
            color: #e5c158;
            font-weight: 900;
            font-size: 11px;
            padding: 4px 7px;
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
        /* Touch-friendly segmented controls & buttons */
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
