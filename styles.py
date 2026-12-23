import streamlit as st

MOBILE_CSS = """<style>
header[data-testid="stHeader"], div[data-testid="stToolbar"], #MainMenu, .viewerBadge_container__r5tak, footer { display: none !important; }

html, body, .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background: radial-gradient(circle at 50% 0%, #121622 0%, #06070a 68%);
    color: #f4f4f6;
}
.block-container {
    padding-top: 0.45rem !important;
    padding-bottom: 5.5rem !important;
    max-width: 780px !important;
}

div[data-testid="stRadio"] > div {
    display: grid !important;
    grid-template-columns: repeat(5, 1fr) !important;
    background: #0b0e14;
    padding: 4px;
    border-radius: 14px;
    border: 1px solid rgba(212, 175, 55, 0.35);
    gap: 4px;
}
div[data-testid="stRadio"] label {
    background: #121621;
    border-radius: 10px;
    padding: 9px 4px !important;
    min-height: 44px;
    border: 1px solid #1f2536;
    cursor: pointer;
    font-weight: 700;
    font-size: 0.82rem !important;
    color: #d1d5db;
    display: flex !important;
    align-items: center;
    justify-content: center;
    text-align: center;
    margin: 0 !important;
}
div[data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(135deg, #881337, #991b1b) !important;
    color: #ffffff !important;
    border-color: #d4af37 !important;
    box-shadow: 0 3px 12px rgba(212, 175, 55, 0.25);
}
div[data-testid="stRadio"] label[data-testid="stWidgetLabel"] { display: none !important; }

div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #881337 0%, #991b1b 100%) !important;
    color: #ffffff !important;
    border: 1px solid #d4af37 !important;
    font-weight: 800 !important;
    border-radius: 14px !important;
    min-height: 48px !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.3px;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.5);
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: #111520 !important;
    color: #e5e7eb !important;
    border: 1px solid #262d40 !important;
    border-radius: 12px !important;
    min-height: 44px !important;
    font-weight: 600 !important;
}

.hero-banner {
    display: flex; align-items: center; gap: 11px;
    background: linear-gradient(135deg, #090b10 0%, #111521 58%, #230a12 100%);
    border: 1px solid rgba(212, 175, 55, 0.52); border-radius: 14px;
    padding: 8px 12px; margin-bottom: 8px;
}
.hero-logo { width: 44px; height: 44px; object-fit: contain; flex-shrink: 0; }
.hero-text { flex: 1; min-width: 0; }
.hero-banner h1 {
    font-family: 'Cinzel', Georgia, serif; margin: 0;
    font-size: 1.08rem; color: #ffffff; letter-spacing: 1.1px; font-weight: 800;
}
.hero-banner h1 span { color: #e5c158; }
.hero-banner p { margin: 2px 0 0 0; color: #9ca3af; font-size: 0.74rem; }

.bout-split {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 8px;
    margin: 6px 0 8px 0;
}
.corner-red {
    background: linear-gradient(135deg, rgba(127, 29, 29, 0.44), rgba(17, 21, 32, 0.92));
    border: 1px solid rgba(244, 63, 94, 0.45);
    border-radius: 12px;
    padding: 9px 10px;
    text-align: left;
}
.corner-blue {
    background: linear-gradient(135deg, rgba(17, 21, 32, 0.92), rgba(30, 58, 138, 0.44));
    border: 1px solid rgba(59, 130, 246, 0.45);
    border-radius: 12px;
    padding: 9px 10px;
    text-align: right;
}
.corner-tag-r { font-size: 10px; font-weight: 800; color: #fda4af; letter-spacing: 0.7px; text-transform: uppercase; }
.corner-tag-b { font-size: 10px; font-weight: 800; color: #93c5fd; letter-spacing: 0.7px; text-transform: uppercase; }
.fighter-name { font-size: 1.02rem; font-weight: 800; color: #ffffff; line-height: 1.2; margin: 2px 0; }
.fighter-meta { font-size: 0.73rem; color: #cbd5e1; font-weight: 600; }
.vs-badge {
    background: #0b0e14; border: 1px solid #d4af37; color: #e5c158;
    font-weight: 900; font-size: 0.72rem; padding: 5px 7px; border-radius: 999px;
}

.sponsor-card {
    display: flex; align-items: center; gap: 12px;
    background: linear-gradient(90deg, #0d1017 0%, #1a160c 100%);
    border: 1px solid rgba(212, 175, 55, 0.55); border-left: 4px solid #d4af37;
    border-radius: 12px; padding: 9px 12px; margin: 6px 0 8px 0;
}
.hof-strip {
    background: linear-gradient(90deg, #1b1508 0%, #2b1f09 50%, #1b1508 100%);
    border: 1px solid #d4af37; border-radius: 12px; padding: 8px 12px; margin: 6px 0 8px 0;
    font-size: 12.5px; color: #f3d98b;
}
.badge-pill {
    display: inline-block; padding: 3px 9px; border-radius: 999px;
    font-size: 11px; font-weight: 700; margin-bottom: 4px;
}
div[data-baseweb="select"] input, [role="combobox"] { caret-color: transparent !important; }
</style>"""

def inject_mobile_css():
    st.markdown(MOBILE_CSS, unsafe_allow_html=True)
