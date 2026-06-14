import streamlit as st
import os
import base64
import threading
import http.server
import functools
import utils
import summarizer
import transcriber
import settings_page
import analytics

# ── Background HTTP server for auth.html ──────────────────────────────────
import socket as _socket

_AUTH_SERVER_PORT = 8080
_AUTH_SERVER_DIR  = os.path.dirname(os.path.abspath(__file__))

def _is_port_in_use(port: int) -> bool:
    """Return True if something is already listening on *port*."""
    with _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

def _start_auth_server():
    """Serve the project directory so auth.html renders as a real HTML page."""
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler,
        directory=_AUTH_SERVER_DIR,
    )
    class _ReusableTCPServer(http.server.HTTPServer):
        allow_reuse_address = True

    server = _ReusableTCPServer(("", _AUTH_SERVER_PORT), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

# Start the server if nothing is yet listening on port 8080
if not _is_port_in_use(_AUTH_SERVER_PORT):
    _start_auth_server()


# --- 1. SETTINGS ---
st.set_page_config(page_title="Voxxa Pro", page_icon="🎙️", layout="wide")

AUTH_URL = "http://localhost:8080/auth.html"

# --- 2. THE REFINED CSS ---
st.markdown("""
    <style>
    /* ── Dark animated gradient background ── */
    .stApp {
        background: linear-gradient(135deg, #0b0e14 0%, #0f1629 50%, #0d0a1e 100%);
        background-size: 300% 300%;
        animation: gradientShift 8s ease infinite;
        color: #f9fafb;
        font-family: 'Inter', sans-serif;
    }
    @keyframes gradientShift {
        0%   { background-position: 0% 50%; }
        50%  { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: rgba(15, 23, 42, 0.85) !important;
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 4px 0 24px rgba(0, 0, 0, 0.40);
    }
    [data-testid="stSidebar"] * { color: #d1d5db !important; }
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        color: #a5b4fc !important;
        border-radius: 12px !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(99, 102, 241, 0.15) !important;
        border-color: #6366f1 !important;
    }

    /* ── Brand Header ── */
    .brand-section {
        text-align: center;
        padding-top: 10px;
        margin-bottom: 20px;
    }
    .brand-title {
        font-size: 1.6rem;
        font-weight: 900;
        letter-spacing: 4px;
        margin-bottom: -8px !important;
        color: #f9fafb;
    }
    .brand-subtitle {
        font-size: 0.7rem;
        color: #818cf8;
        text-transform: uppercase;
        letter-spacing: 2px;
        font-weight: 600;
    }

    /* ── Hero ── */
    .hero-container {
        text-align: center;
        margin-top: 10px;
    }
    .hero-main-title {
        font-size: 4rem;
        font-weight: 800;
        line-height: 0.8 !important;
        margin: 0 !important;
        padding: 0 !important;
        color: #f9fafb;
    }
    .accent-text {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .motto-text {
        font-size: 1rem;
        color: #9ca3af;
        font-style: italic;
        margin-top: 10px !important;
        margin-bottom: 40px;
    }

    /* ── File Uploader ── */
    [data-testid="stFileUploader"] {
        max-width: 600px;
        margin: 0 auto;
        background: rgba(255, 255, 255, 0.04) !important;
        backdrop-filter: blur(20px);
        border: 2px dashed #6366f1 !important;
        border-radius: 24px !important;
        padding: 20px !important;
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.15);
    }
    [data-testid="stFileUploader"] * { color: #d1d5db !important; }

    /* ── Primary Button ── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 14px !important;
        font-weight: 600 !important;
        box-shadow: 0 8px 24px rgba(99, 102, 241, 0.40) !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button[kind="primary"]:hover {
        filter: brightness(1.10) !important;
        box-shadow: 0 12px 32px rgba(99, 102, 241, 0.55) !important;
    }

    /* ── Feature Grid ── */
    .feature-grid {
        display: flex;
        justify-content: center;
        gap: 20px;
        margin-top: 50px;
    }
    .feature-box {
        background: rgba(255, 255, 255, 0.04);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.30);
        padding: 20px;
        border-radius: 20px;
        width: 260px;
        text-align: center;
    }
    .feature-box h4 { margin-bottom: 5px; color: #818cf8; font-size: 1rem; }
    .feature-box p  { font-size: 0.8rem; color: #9ca3af; line-height: 1.3; }

    /* ── Hide Default Streamlit UI ── */
    #MainMenu { visibility: hidden; }
    footer    { visibility: hidden; }
    header[data-testid="stHeader"] { display: none !important; }

    /* ── File Uploader: Browse Files button — always readable ── */
    div[data-testid="stFileUploader"] button,
    [data-testid="stFileUploaderDropzoneInput"] + div button,
    [data-testid="stFileUploaderDropzone"] button {
        background-color: #f1f5f9 !important;
        color: #1e293b !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }
    div[data-testid="stFileUploader"] button:hover,
    [data-testid="stFileUploaderDropzoneInput"] + div button:hover,
    [data-testid="stFileUploaderDropzone"] button:hover {
        background-color: #e2e8f0 !important;
        color: #0f172a !important;
        border-color: #94a3b8 !important;
    }

    /* ── File Uploader inner dropzone ── */
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(30, 27, 75, 0.55) !important;
        border: 1px solid rgba(99, 102, 241, 0.35) !important;
        border-radius: 16px !important;
    }
    [data-testid="stFileUploaderDropzone"] * { color: #c7d2fe !important; }

    /* ── Primary action buttons — force white text + gradient always visible ── */
    div[data-testid="stButton"] > button[kind="primary"],
    .stButton > button[kind="primary"],
    div[data-testid="stButton"] > button[kind="primary"]:not(:hover) {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        text-shadow: 0 1px 3px rgba(0, 0, 0, 0.35) !important;
        border: none !important;
        opacity: 1 !important;
    }
    div[data-testid="stButton"] > button[kind="primary"]:hover,
    .stButton > button[kind="primary"]:hover {
        filter: brightness(1.12) !important;
        color: #ffffff !important;
        box-shadow: 0 12px 32px rgba(99, 102, 241, 0.55) !important;
    }

    /* ── Secondary / ghost buttons — ensure readable text ── */
    div[data-testid="stButton"] > button:not([kind="primary"]),
    .stButton > button:not([kind="primary"]) {
        color: #a5b4fc !important;
        border: 1px solid rgba(99, 102, 241, 0.35) !important;
        background: rgba(99, 102, 241, 0.08) !important;
    }
    div[data-testid="stButton"] > button:not([kind="primary"]):hover,
    .stButton > button:not([kind="primary"]):hover {
        background: rgba(99, 102, 241, 0.18) !important;
        color: #c7d2fe !important;
        border-color: #6366f1 !important;
    }
    </style>
""", unsafe_allow_html=True)

# --- 3. SESSION STATE ---
if "processed_data"   not in st.session_state: st.session_state.processed_data   = None
if "authenticated"    not in st.session_state: st.session_state.authenticated    = False
if "current_view"     not in st.session_state: st.session_state.current_view     = "dashboard"
if "user_settings"    not in st.session_state: st.session_state.user_settings    = settings_page.load_settings()

# --- 4. AUTH GUARD ---
# If the user came from Firebase login, the URL will have ?authenticated=true
# We store it in session_state so page refreshes don't kick them out.
if st.query_params.get("authenticated") == "true":
    st.session_state.authenticated = True
    st.query_params.clear()

if not st.session_state.authenticated:
    st.markdown(f"<meta http-equiv='refresh' content='0; url={AUTH_URL}'>", unsafe_allow_html=True)
    st.stop()

# --- 5. THEME CSS (reads _active_theme which is set synchronously on save for instant switching) ---
# Fall back to user_settings on first load (before any save has happened).
_theme = st.session_state.get("_active_theme") or st.session_state.user_settings.get("theme", "dark")
if _theme == "light":
    st.markdown("""
        <style>
        /* ═══════════════════════════════════════════════════════
           VOXXA LIGHT MODE — COMPREHENSIVE LEGIBILITY OVERRIDES
           ═══════════════════════════════════════════════════════ */

        /* ── CSS custom properties ── */
        :root {
            --text-primary:   #1A1A1A;
            --text-secondary: #4A5568;
            --accent:         #7b61ff;
            --accent-dark:    #1E3A8A;
            --bg-card:        rgba(0, 0, 0, 0.03);
            --border-card:    rgba(0, 0, 0, 0.10);
        }

        /* ── App background ── */
        .stApp {
            background: linear-gradient(135deg, #f0f4ff 0%, #e8eeff 50%, #f3f0ff 100%) !important;
            background-size: 300% 300% !important;
            animation: gradientShift 8s ease infinite !important;
            color: var(--text-primary) !important;
        }

        /* ── Global text elements ── */
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
            color: var(--text-primary) !important;
        }
        .stApp p, .stApp span, .stApp li, .stApp td, .stApp th {
            color: var(--text-secondary) !important;
        }
        /* Streamlit widget labels */
        .stApp label,
        .stApp .stSelectbox label,
        .stApp .stTextInput label,
        .stApp .stTextArea label,
        .stApp .stToggle label,
        .stApp .stCheckbox label,
        .stApp .stRadio label,
        .stApp .stFileUploader label,
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] span {
            color: var(--text-primary) !important;
        }
        /* Captions / sub-labels */
        .stApp [data-testid="stCaptionContainer"] p,
        .stApp .stCaption,
        .stApp small {
            color: var(--text-secondary) !important;
        }
        /* Streamlit markdown text */
        .stApp .stMarkdown p,
        .stApp .stMarkdown li,
        .stApp .stMarkdown span {
            color: var(--text-secondary) !important;
        }
        /* Tab labels */
        .stApp [data-baseweb="tab"] span,
        .stApp [data-baseweb="tab"] p,
        .stApp [data-baseweb="tab"] {
            color: var(--text-primary) !important;
        }
        .stApp [aria-selected="true"][data-baseweb="tab"] {
            border-bottom-color: var(--accent) !important;
        }
        /* Tooltip / info icons */
        .stApp [data-testid="stTooltipIcon"] svg,
        .stApp .stHelp { color: var(--accent-dark) !important; }
        /* Select & input values */
        .stApp [data-baseweb="select"] *,
        .stApp [data-baseweb="input"] *,
        .stApp input, .stApp textarea, .stApp select {
            color: var(--text-primary) !important;
            background-color: rgba(255,255,255,0.80) !important;
            border-color: rgba(0,0,0,0.15) !important;
        }
        .stApp [data-baseweb="select"] [data-testid="stMarkdownContainer"] p { color: var(--text-primary) !important; }

        /* ── Sidebar ── */
        [data-testid="stSidebar"] {
            background: rgba(238, 242, 255, 0.95) !important;
            border-right: 1px solid rgba(99, 102, 241, 0.20) !important;
        }
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] *,
        [data-testid="stSidebarContent"],
        [data-testid="stSidebarContent"] * {
            color: var(--text-primary) !important;
        }
        [data-testid="stSidebar"] strong,
        [data-testid="stSidebar"] b {
            color: var(--text-primary) !important;
        }
        [data-testid="stSidebar"] .stButton > button {
            background: rgba(123, 97, 255, 0.10) !important;
            border: 1px solid rgba(123, 97, 255, 0.35) !important;
            color: var(--accent) !important;
            font-weight: 600 !important;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(123, 97, 255, 0.20) !important;
            border-color: var(--accent) !important;
        }
        /* Divider line */
        [data-testid="stSidebar"] hr {
            border-color: rgba(0,0,0,0.12) !important;
        }

        /* ── Brand / Hero section ── */
        .brand-title     { color: var(--text-primary) !important; }
        .brand-subtitle  { color: var(--accent) !important; }
        .hero-main-title { color: var(--text-primary) !important; }
        .motto-text      { color: var(--text-secondary) !important; }

        /* ── Feature boxes ── */
        .feature-box {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-card) !important;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06) !important;
        }
        .feature-box h4  { color: var(--accent) !important; }
        .feature-box p   { color: var(--text-secondary) !important; }

        /* ── File uploader ── */
        [data-testid="stFileUploader"] {
            background: var(--bg-card) !important;
            border-color: rgba(123,97,255,0.40) !important;
        }
        [data-testid="stFileUploader"] * { color: var(--text-primary) !important; }
        [data-testid="stFileUploaderDropzone"] {
            background: rgba(255,255,255,0.70) !important;
            border-color: rgba(123,97,255,0.25) !important;
        }
        [data-testid="stFileUploaderDropzone"] * { color: var(--text-primary) !important; }

        /* ── File uploader: Browse Files button — light bg, dark readable text ── */
        div[data-testid="stFileUploader"] button,
        [data-testid="stFileUploaderDropzone"] button {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div[data-testid="stFileUploader"] button:hover,
        [data-testid="stFileUploaderDropzone"] button:hover {
            background-color: #f1f5f9 !important;
            color: #0f172a !important;
            border-color: #94a3b8 !important;
        }

        /* ── Primary button (Analyze / Save) — always white text on gradient ── */
        div[data-testid="stButton"] > button[kind="primary"],
        .stButton > button[kind="primary"],
        div[data-testid="stButton"] > button[kind="primary"]:not(:hover) {
            background: linear-gradient(135deg, var(--accent) 0%, #6d28d9 100%) !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            text-shadow: 0 1px 3px rgba(0, 0, 0, 0.40) !important;
            border: none !important;
            box-shadow: 0 4px 16px rgba(123,97,255,0.35) !important;
            opacity: 1 !important;
        }
        div[data-testid="stButton"] > button[kind="primary"]:hover,
        .stButton > button[kind="primary"]:hover {
            filter: brightness(1.10) !important;
            color: #ffffff !important;
            box-shadow: 0 8px 24px rgba(123,97,255,0.55) !important;
        }

        /* ── Secondary / ghost buttons ── */
        div[data-testid="stButton"] > button:not([kind="primary"]),
        .stButton > button:not([kind="primary"]) {
            color: var(--accent) !important;
            border: 1px solid rgba(123,97,255,0.40) !important;
            background: rgba(123,97,255,0.08) !important;
        }
        div[data-testid="stButton"] > button:not([kind="primary"]):hover,
        .stButton > button:not([kind="primary"]):hover {
            background: rgba(123,97,255,0.18) !important;
            color: var(--accent-dark) !important;
            border-color: var(--accent) !important;
        }

        /* ── Glass proc-cards ── */
        .proc-card {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-card) !important;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06) !important;
        }
        .proc-card-title  { color: var(--accent) !important; }
        .proc-card-status { color: var(--text-secondary) !important; }

        /* ── Connection cards ── */
        .voxxa-conn-card { color: var(--text-primary) !important; }

        /* ── Toast / alerts ── */
        [data-testid="stAlert"] p { color: var(--text-primary) !important; }

        /* ── Status/spinner text ── */
        [data-testid="stStatusWidget"] * { color: var(--text-secondary) !important; }

        /* ── Dividers ── */
        hr { border-color: rgba(0,0,0,0.10) !important; }
        </style>
    """, unsafe_allow_html=True)
elif _theme == "system":
    st.markdown("""
        <style>
        @media (prefers-color-scheme: light) {
            :root { --text-primary:#1A1A1A; --text-secondary:#4A5568; --accent:#7b61ff; --accent-dark:#1E3A8A; }
            .stApp { background: linear-gradient(135deg,#f0f4ff,#e8eeff,#f3f0ff) !important; color: var(--text-primary) !important; }
            .stApp h1,.stApp h2,.stApp h3,.stApp h4 { color: var(--text-primary) !important; }
            .stApp p,.stApp span,.stApp label { color: var(--text-secondary) !important; }
            [data-testid="stSidebar"] { background: rgba(238,242,255,0.95) !important; }
            [data-testid="stSidebar"] * { color: var(--text-primary) !important; }
            .hero-main-title, .brand-title { color: var(--text-primary) !important; }
            .proc-card { background: rgba(0,0,0,0.03) !important; border-color: rgba(0,0,0,0.10) !important; }
            .proc-card-title { color: var(--accent) !important; }
            .proc-card-status { color: var(--text-secondary) !important; }
            div[data-testid="stButton"] > button[kind="primary"],
            .stButton > button[kind="primary"] {
                background: linear-gradient(135deg, #7b61ff 0%, #6d28d9 100%) !important;
                color: #ffffff !important;
                font-weight: 700 !important;
                text-shadow: 0 1px 3px rgba(0,0,0,0.40) !important;
                border: none !important;
                opacity: 1 !important;
            }
            div[data-testid="stFileUploader"] button,
            [data-testid="stFileUploaderDropzone"] button {
                background-color: #ffffff !important;
                color: #1e293b !important;
                border: 1px solid #cbd5e1 !important;
                font-weight: 600 !important;
            }
        }
        </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
        <style>
        /* Dark theme markdown readability overrides */
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stMarkdownContainer"] h5,
        [data-testid="stMarkdownContainer"] h6,
        [data-testid="stMarkdownContainer"] span,
        [data-testid="stMarkdownContainer"] strong,
        [data-testid="stMarkdownContainer"] b {
            color: #f8fafc !important;
        }

        [data-testid="stMarkdownContainer"] > div,
        [data-testid="stMarkdownContainer"] > div * {
            color: #f8fafc !important;
        }

        [data-testid="stMarkdownContainer"] a {
            color: #93c5fd !important;
        }
        </style>
    """, unsafe_allow_html=True)

# --- 6. MAIN DASHBOARD ---
def main_dashboard():
    # --- Sidebar ---
    with st.sidebar:
        _s = st.session_state.user_settings
        _display_name = _s.get("display_name", "Voxxa User")
        _profile_pic  = _s.get("profile_pic")

        # Avatar + name
        if _profile_pic:
            try:
                _img_bytes = base64.b64decode(_profile_pic)
                st.image(_img_bytes, width=72, caption="")
            except Exception:
                st.markdown("## 👤")
        else:
            st.markdown(
                "<div style='width:64px;height:64px;border-radius:50%;"
                "background:linear-gradient(135deg,#6366f1,#8b5cf6);"
                "display:flex;align-items:center;justify-content:center;"
                "font-size:1.8rem;margin-bottom:6px;'>👤</div>",
                unsafe_allow_html=True,
            )
        st.markdown(f"**{_display_name}**")
        st.markdown("<p style='color:#10b981; font-size:0.8rem; margin-top:-8px;'>● Online</p>", unsafe_allow_html=True)
        st.divider()
        if st.button("⚙️ User Settings", use_container_width=True):
            st.session_state.current_view = "settings"
            st.rerun()
        if st.button("📊 Usage Analytics", use_container_width=True):
            st.session_state.current_view = "analytics"
            st.rerun()
        st.write("")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.processed_data = None
            st.session_state.authenticated  = False
            st.session_state.current_view   = "dashboard"
            st.markdown(f"<meta http-equiv='refresh' content='0; url={AUTH_URL}'>", unsafe_allow_html=True)
            st.stop()

    # --- Top Branding ---
    st.markdown("""
        <div class="brand-section">
            <h3 class="brand-title">VOXXA</h3>
            <p class="brand-subtitle">Smart meeting transcriber</p>
        </div>
    """, unsafe_allow_html=True)

    # --- Hero Section (Shortened Spacing Fix) ---
    st.markdown("""
        <div class="hero-container">
            <h1 class="hero-main-title">
                Intelligence starts with<br>
                <span class="accent-text">a conversation.</span>
            </h1>
            <p class="motto-text">"We listen, so you don't have to"</p>
        </div>
    """, unsafe_allow_html=True)

    # --- Central Upload ---
    uploaded_file = st.file_uploader("", type=["mp3", "wav"])

    if uploaded_file:
        st.audio(uploaded_file)
    if st.button("🚀 Analyze Meeting Intelligence", type="primary", use_container_width=True):
        if not uploaded_file:
            st.warning("Please upload an audio file first.")
        else:
            _cfg = st.session_state.user_settings
            with st.status("Voxxa AI is parsing...", expanded=True):
                with open("temp.mp3", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                try:
                    st.write(f"🌐 Language: **{_cfg.get('language', 'English - US')}**")
                    st.write(f"🎤 Speaker diarization: **{'On' if _cfg.get('diarization', True) else 'Off'}**")

                    # process_meeting_data now returns (text, metadata)
                    text, _meta = utils.process_meeting_data(
                        "temp.mp3",
                        language=_cfg.get("language", "English - US"),
                        diarize=_cfg.get("diarization", True),
                    )

                    if _cfg.get("auto_summarize", False):
                        st.write("🧠 Auto-summarization is ON — generating summary...")
                        summ = summarizer.generate_summary(text)
                    else:
                        summ = None

                    st.session_state.processed_data = {"t": text, "s": summ}

                    # ── Log to usage_logs.csv ──
                    analytics.log_meeting(
                        filename          = uploaded_file.name,
                        duration_seconds  = _meta.get("duration_seconds", 0),
                        language          = _cfg.get("language", "English - US"),
                        speakers_detected = _meta.get("speakers_detected", 1),
                        summary           = summ,
                        status            = "Completed",
                        filesize_bytes    = uploaded_file.size,
                    )

                    st.rerun()
                except Exception as e:
                    analytics.log_meeting(
                        filename          = getattr(uploaded_file, "name", "unknown"),
                        duration_seconds  = 0,
                        language          = _cfg.get("language", "English - US"),
                        speakers_detected = 0,
                        summary           = None,
                        status            = "Failed",
                        filesize_bytes    = getattr(uploaded_file, "size", 0),
                    )
                    st.error(f"Analysis failed: {str(e)}")

    # --- Bottom Features ---
    if not st.session_state.processed_data and not uploaded_file:
        st.markdown("""
            <div class="feature-grid">
                <div class="feature-box">
                    <h4>🔒 Secure</h4>
                    <p>Encrypted processing. Your data is never stored permanently.</p>
                </div>
                <div class="feature-box">
                    <h4>👥 Diarized</h4>
                    <p>Advanced speaker identification for multiple unique voices.</p>
                </div>
                <div class="feature-box">
                    <h4>🧠 Smart</h4>
                    <p>Powered by Gemini for rapid, context-aware summaries.</p>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # --- Results Display ---
    if st.session_state.processed_data:
        st.divider()

        # ── inject export-button style ──────────────────────────────
        st.markdown("""
        <style>
        /* Transcript export btn — indigo outline */
        [data-testid="stDownloadButton"][aria-label="export_transcript"] > button,
        .export-transcript-btn > button {
            background: rgba(99,102,241,0.12) !important;
            border: 1px solid rgba(99,102,241,0.45) !important;
            color: #a5b4fc !important;
            border-radius: 12px !important;
            font-weight: 600 !important;
        }
        /* Summary export btn — violet outline */
        .export-summary-btn > button {
            background: rgba(139,92,246,0.12) !important;
            border: 1px solid rgba(139,92,246,0.45) !important;
            color: #c4b5fd !important;
            border-radius: 12px !important;
            font-weight: 600 !important;
        }
        /* Combined download — solid indigo/violet */
        .export-combined-btn > button {
            background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
            border: none !important;
            color: #ffffff !important;
            border-radius: 14px !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
            letter-spacing: 0.5px !important;
            box-shadow: 0 8px 28px rgba(99,102,241,0.45) !important;
        }
        .export-combined-btn > button:hover {
            filter: brightness(1.10) !important;
            box-shadow: 0 12px 36px rgba(99,102,241,0.60) !important;
        }
        </style>
        """, unsafe_allow_html=True)

        _t   = st.session_state.processed_data["t"]
        _sum = st.session_state.processed_data.get("s")

        c1, c2 = st.columns(2)

        # ── Column 1 — Transcript ───────────────────────────────────
        with c1:
            st.markdown(
                f"<div style='background:rgba(255,255,255,0.06); backdrop-filter:blur(20px); padding:20px;"
                f" border-radius:20px; border:1px solid rgba(255,255,255,0.12);"
                f" box-shadow:0 8px 32px rgba(0,0,0,0.30); color:#f8fafc;'>"
                f"<h3 style='color:#818cf8;'>📜 Transcript</h3>"
                f"{_t}</div>",
                unsafe_allow_html=True,
            )
            # Export Transcript button
            st.markdown("<div class='export-transcript-btn'>", unsafe_allow_html=True)
            st.download_button(
                label="📄 Export Transcript",
                data=utils.build_transcript_pdf(_t),
                file_name="Voxxa_Transcript.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="dl_transcript",
            )
            st.markdown("</div>", unsafe_allow_html=True)

        # ── Column 2 — AI Insights ──────────────────────────────────
        with c2:
            if _sum:
                st.markdown(
                    f"<div style='background:rgba(255,255,255,0.06); backdrop-filter:blur(20px); padding:20px;"
                    f" border-radius:20px; border:1px solid rgba(255,255,255,0.12);"
                    f" box-shadow:0 8px 32px rgba(0,0,0,0.30); color:#f8fafc;'>"
                    f"<h3 style='color:#818cf8;'>🧠 AI Insights</h3>{_sum}</div>",
                    unsafe_allow_html=True,
                )
                # Export Summary button
                st.markdown("<div class='export-summary-btn'>", unsafe_allow_html=True)
                st.download_button(
                    label="📋 Export Summary",
                    data=utils.build_summary_pdf(_sum),
                    file_name="Voxxa_Summary.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_summary",
                )
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown(
                    "<div style='background:rgba(255,255,255,0.06); backdrop-filter:blur(20px); padding:20px;"
                    " border-radius:20px; border:1px solid rgba(255,255,255,0.12);"
                    " box-shadow:0 8px 32px rgba(0,0,0,0.30); color:#f8fafc;'>"
                    "<h3 style='color:#818cf8;'>🧠 AI Insights</h3>"
                    "<p style='color:#cbd5e1;'>Auto-summarization is off. Click below to generate.</p></div>",
                    unsafe_allow_html=True,
                )
                if st.button("🧠 Generate AI Summary", type="primary", use_container_width=True):
                    with st.spinner("Generating summary..."):
                        try:
                            _s = summarizer.generate_summary(_t)
                            st.session_state.processed_data["s"] = _s
                            st.rerun()
                        except Exception as _e:
                            st.error(f"Summary failed: {str(_e)}")

        # ── Full-width Combined Download ────────────────────────────
        st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
        _combined_bytes, _combined_name = utils.build_combined_pdf(_t, _sum)

        # Label adapts: note if summary is missing
        _pkg_label = (
            "📦 Download Complete Meeting Intelligence Package"
            if _sum
            else "📦 Download Transcript Package  (summary not yet generated)"
        )
        st.markdown("<div class='export-combined-btn'>", unsafe_allow_html=True)
        st.download_button(
            label=_pkg_label,
            data=_combined_bytes,
            file_name=_combined_name,
            mime="application/pdf",
            use_container_width=True,
            key="dl_combined",
        )
        st.markdown("</div>", unsafe_allow_html=True)
        st.caption(f"📁 File: {_combined_name}  ·  PDF  ·  Includes summary + full transcript")


# --- EXECUTION ROUTER ---
if st.session_state.current_view == "settings":
    settings_page.render_settings_page()
elif st.session_state.current_view == "analytics":
    analytics.render_analytics_page()
else:
    main_dashboard()
