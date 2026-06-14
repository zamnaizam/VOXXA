import streamlit as st
import json
import os
import base64

SETTINGS_FILE = "users.json"

LANGUAGES = [
    "English - US",
    "English - UK",
    "Malayalam",
    "Hindi",
    "Tamil",
    "Arabic",
    "Spanish",
    "French",
    "German",
    "Japanese",
    "Chinese - Mandarin",
]

RETENTION_OPTIONS = {
    "30 days": 30,
    "60 days": 60,
    "90 days": 90,
    "Never delete": 0,
}


# ─────────────────────────────────────────────────────────────────────────────
# Persistence
# ─────────────────────────────────────────────────────────────────────────────

def load_settings() -> dict:
    """Load user settings from JSON file, merging with defaults."""
    defaults = {
        "display_name": "Voxxa User",
        "profile_pic": None,
        "language": "English - US",
        "diarization": True,
        "auto_summarize": False,
        "theme": "dark",
        "email_notifications": False,
        "browser_notifications": False,
        "data_retention_days": 90,
        "google_connected": False,
        "outlook_connected": False,
        "email": "",
    }
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
                defaults.update(data.get("settings", {}))
    except Exception:
        pass
    return defaults


def save_settings(settings_dict: dict) -> bool:
    """Persist settings dictionary to JSON file."""
    try:
        data = {}
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r") as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    data = {}
        data["settings"] = settings_dict
        with open(SETTINGS_FILE, "w") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Main render entry point
# ─────────────────────────────────────────────────────────────────────────────

def render_settings_page():
    """Render the complete settings page with all sections."""

    # Work on a copy so unsaved changes don't pollute session state
    settings: dict = st.session_state.user_settings.copy()

    # ── Inject theme-aware CSS for settings page elements ──
    _cur_theme = st.session_state.get("_active_theme") or settings.get("theme", "dark")
    _is_light = _cur_theme == "light"

    st.markdown(f"""
        <style>
        /* Settings page-level theme tokens */
        .settings-page {{
            --sp-text-primary:   {'#1A1A1A' if _is_light else '#f9fafb'};
            --sp-text-secondary: {'#4A5568' if _is_light else '#9ca3af'};
            --sp-heading:        {'#7b61ff' if _is_light else '#818cf8'};
            --sp-card-bg:        {'rgba(0,0,0,0.03)' if _is_light else 'rgba(255,255,255,0.04)'};
            --sp-card-border:    {'rgba(0,0,0,0.10)' if _is_light else 'rgba(255,255,255,0.08)'};
            --sp-accent:         {'#7b61ff' if _is_light else '#818cf8'};
        }}
        .sp-page-title  {{ color: var(--sp-text-primary); font-size:1.6rem; font-weight:800; margin:0; padding-top:6px; }}
        .sp-section-header {{
            color: var(--sp-heading);
            margin: 0 0 14px 0;
            font-size: 0.88rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1.5px;
        }}
        .sp-card-text-primary   {{ color: var(--sp-text-primary) !important; }}
        .sp-card-text-secondary {{ color: var(--sp-text-secondary) !important; }}
        .sp-conn-card {{
            background: var(--sp-card-bg);
            border: 1px solid var(--sp-card-border);
            border-radius: 16px;
            padding: 20px;
            text-align: center;
            margin-bottom: 10px;
        }}
        .sp-conn-name  {{ color: var(--sp-text-primary); font-weight:600; margin-bottom:4px; }}
        .sp-conn-desc  {{ color: var(--sp-text-secondary); font-size:0.72rem; margin-top:6px; }}
        /* Ensure inline sub-text overrides in light mode */
        {'body .stMarkdown p, body .stMarkdown span { color: #4A5568 !important; }' if _is_light else ''}
        </style>
    """, unsafe_allow_html=True)

    # ── Page header ──────────────────────────────────────────────────
    col_back, col_title = st.columns([1, 7])
    with col_back:
        if st.button("← Dashboard", use_container_width=True):
            st.session_state.current_view = "dashboard"
            st.rerun()
    with col_title:
        st.markdown(
            "<h2 class='sp-page-title'>⚙️ User Settings</h2>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom:6px'></div>", unsafe_allow_html=True)

    # ── Tabs ─────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        "👤  Profile & Account",
        "🎙️  Transcription",
        "🎨  Interface",
        "🔒  Security & Data",
    ])

    # ═══════════════════════════════════════════════════
    # TAB 1 — Profile & Account
    # ═══════════════════════════════════════════════════
    with tab1:
        _section_header("Profile Customization")

        pic_col, info_col = st.columns([1, 3])

        with pic_col:
            # Display current avatar
            if settings.get("profile_pic"):
                try:
                    img_bytes = base64.b64decode(settings["profile_pic"])
                    st.image(img_bytes, width=110, caption="")
                except Exception:
                    _avatar_placeholder()
            else:
                _avatar_placeholder()

            new_pic = st.file_uploader(
                "Upload photo",
                type=["jpg", "jpeg", "png"],
                label_visibility="collapsed",
                key="pic_upload",
            )
            if new_pic:
                settings["profile_pic"] = base64.b64encode(new_pic.read()).decode()
                st.success("Photo ready — save to apply.")

        with info_col:
            settings["display_name"] = st.text_input(
                "Display Name",
                value=settings.get("display_name", "Voxxa User"),
                placeholder="Your name",
            )
            st.markdown(
                "<p style='font-size:0.78rem; color:#6b7280; margin-top:4px;'>"
                "This name appears in the sidebar and across the app.</p>",
                unsafe_allow_html=True,
            )

        st.markdown("<div style='margin:18px 0'></div>", unsafe_allow_html=True)
        _section_header("Email & Password")

        em_col, pw_col = st.columns([3, 2])
        with em_col:
            st.text_input(
                "Account Email",
                value=settings.get("email") or "Managed by Firebase Auth",
                disabled=True,
                help="Email address is managed by Firebase Authentication.",
            )
        with pw_col:
            st.markdown("<div style='margin-top:26px'></div>", unsafe_allow_html=True)
            if st.button("🔑 Send Reset Email", use_container_width=True):
                st.info("A password reset link would be sent to your registered email.")

        _save_button("profile", settings)

    # ═══════════════════════════════════════════════════
    # TAB 2 — Transcription Preferences
    # ═══════════════════════════════════════════════════
    with tab2:
        _section_header("Default Language")

        lang_list = LANGUAGES
        cur_lang = settings.get("language", "English - US")
        lang_idx = lang_list.index(cur_lang) if cur_lang in lang_list else 0

        settings["language"] = st.selectbox(
            "Primary language for transcription",
            options=lang_list,
            index=lang_idx,
            help="Applied automatically on every upload — no need to re-select each time.",
        )

        st.markdown("<div style='margin:22px 0'></div>", unsafe_allow_html=True)
        _section_header("Processing Options")

        # ── Glass-card CSS injected once ──
        st.markdown("""
        <style>
        .proc-card {
            background: rgba(255,255,255,0.04);
            border: 1px solid rgba(255,255,255,0.10);
            border-radius: 15px;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            min-height: 120px;
            padding: 18px 20px 14px;
            display: flex;
            flex-direction: column;
            gap: 6px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.20);
        }
        .proc-card-title {
            font-size: 0.92rem;
            font-weight: 700;
            color: #c7d2fe;
            margin-bottom: 2px;
        }
        .proc-card-status {
            font-size: 0.78rem;
            color: #9ca3af;
            min-height: 1.2em;   /* prevents layout shift when text changes */
            line-height: 1.4;
        }
        </style>
        """, unsafe_allow_html=True)

        c1, c2 = st.columns(2)

        with c1:
            diarize_val = settings.get("diarization", True)
            diarize_status = "✅ Speakers will be identified &amp; labeled" if diarize_val else "⚠️ All speech merged into one transcript block"
            st.markdown(f"""
            <div class='proc-card'>
                <div class='proc-card-title'>🎤 Speaker Diarization</div>
                <div class='proc-card-status' id='diarize-status'>{diarize_status}</div>
            </div>
            """, unsafe_allow_html=True)
            settings["diarization"] = st.toggle(
                "Enable Speaker Diarization",
                value=diarize_val,
                label_visibility="collapsed",
                help="Identifies and labels each different speaker in the recording.",
            )

        with c2:
            auto_sum_val = settings.get("auto_summarize", False)
            auto_sum_status = "✅ Summary generates automatically after transcription" if auto_sum_val else "ℹ️ Click 'Generate Summary' manually after transcription"
            st.markdown(f"""
            <div class='proc-card'>
                <div class='proc-card-title'>🧠 Auto-Summarization</div>
                <div class='proc-card-status' id='autosum-status'>{auto_sum_status}</div>
            </div>
            """, unsafe_allow_html=True)
            settings["auto_summarize"] = st.toggle(
                "Enable Auto-Summarization",
                value=auto_sum_val,
                label_visibility="collapsed",
                help="Automatically generate an AI summary once transcription finishes.",
            )

        _save_button("transcription", settings)

    # ═══════════════════════════════════════════════════
    # TAB 3 — Interface & Accessibility
    # ═══════════════════════════════════════════════════
    with tab3:
        _section_header("Appearance / Theme")

        theme_labels = ["🌑 Dark (Default)", "☀️ Light", "💻 System Default"]
        theme_keys   = ["dark", "light", "system"]
        cur_theme    = settings.get("theme", "dark")
        cur_idx      = theme_keys.index(cur_theme) if cur_theme in theme_keys else 0

        chosen_label = st.radio(
            "Theme", options=theme_labels, index=cur_idx, horizontal=True,
            label_visibility="collapsed",
        )
        settings["theme"] = theme_keys[theme_labels.index(chosen_label)]
        st.caption("Theme applies immediately when you click Save Changes below.")

        st.markdown("<div style='margin:22px 0'></div>", unsafe_allow_html=True)
        _section_header("Notification Settings")

        settings["email_notifications"] = st.checkbox(
            "📧 Email me when transcription is ready",
            value=settings.get("email_notifications", False),
        )
        settings["browser_notifications"] = st.checkbox(
            "🔔 Enable browser push notifications",
            value=settings.get("browser_notifications", False),
        )
        if settings["browser_notifications"]:
            st.info(
                "Your browser will ask for notification permission when you save.",
                icon="ℹ️",
            )

        _save_button("interface", settings)

    # ═══════════════════════════════════════════════════
    # TAB 4 — Integration & Security
    # ═══════════════════════════════════════════════════
    with tab4:
        _section_header("Connected Accounts")

        gc, oc = st.columns(2)
        with gc:
            _connection_card(
                "Google Calendar",
                "🔵",
                settings.get("google_connected", False),
                "Sync meetings from Google Calendar for auto-import.",
            )
            if not settings.get("google_connected"):
                if st.button("Connect Google", use_container_width=True, key="connect_google"):
                    st.info("Google Calendar integration coming soon!")

        with oc:
            _connection_card(
                "Microsoft Outlook",
                "🟦",
                settings.get("outlook_connected", False),
                "Sync meetings from Outlook for auto-import.",
            )
            if not settings.get("outlook_connected"):
                if st.button("Connect Outlook", use_container_width=True, key="connect_outlook"):
                    st.info("Outlook integration coming soon!")

        st.markdown("<div style='margin:22px 0'></div>", unsafe_allow_html=True)
        _section_header("Data Retention")

        labels = list(RETENTION_OPTIONS.keys())
        values = list(RETENTION_OPTIONS.values())
        cur_val = settings.get("data_retention_days", 90)
        cur_ret_idx = values.index(cur_val) if cur_val in values else 2

        chosen_label = st.selectbox(
            "Automatically delete transcripts after:",
            options=labels,
            index=cur_ret_idx,
        )
        settings["data_retention_days"] = RETENTION_OPTIONS[chosen_label]

        if RETENTION_OPTIONS[chosen_label] > 0:
            st.caption(f"📅 Transcripts older than {chosen_label} will be removed automatically.")
        else:
            st.caption("⚠️ Transcripts will be kept indefinitely — manage storage manually.")

        _save_button("security", settings)


# ─────────────────────────────────────────────────────────────────────────────
# Private UI helpers
# ─────────────────────────────────────────────────────────────────────────────

def _section_header(title: str):
    st.markdown(
        f"<h4 class='sp-section-header'>{title}</h4>",
        unsafe_allow_html=True,
    )


def _avatar_placeholder():
    st.markdown(
        """
        <div style='width:110px; height:110px; border-radius:50%;
             background:linear-gradient(135deg,#6366f1,#8b5cf6);
             display:flex; align-items:center; justify-content:center;
             font-size:2.8rem; margin-bottom:10px; border:3px solid rgba(99,102,241,0.3);'>
          👤
        </div>
        """,
        unsafe_allow_html=True,
    )


def _connection_card(name: str, logo: str, connected: bool, description: str):
    status_color = "#10b981" if connected else "#6b7280"
    status_text  = "● Connected" if connected else "○ Not connected"
    st.markdown(
        f"""
        <div class='sp-conn-card'>
            <div style='font-size:2rem; margin-bottom:6px;'>{logo}</div>
            <div class='sp-conn-name'>{name}</div>
            <div style='color:{status_color}; font-size:0.78rem; margin-bottom:6px;'>{status_text}</div>
            <div class='sp-conn-desc'>{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _save_button(section_key: str, settings: dict):
    st.markdown("<div style='margin-top:26px'></div>", unsafe_allow_html=True)
    if st.button("💾 Save Changes", type="primary", key=f"save_{section_key}"):
        # Commit to session state first so the running app picks up ALL changes
        # (including theme) on the very next rerun — no extra page load needed.
        st.session_state.user_settings = settings
        # Mirror the theme key at the top level for fast access in app.py
        st.session_state["_active_theme"] = settings.get("theme", "dark")
        if save_settings(settings):
            st.success("✅ Settings saved successfully!")
            st.rerun()
        else:
            st.error("❌ Failed to save. Check file permissions.")
