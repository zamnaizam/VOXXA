import streamlit as st
import os
import re
import csv
import pandas as pd
from datetime import datetime
from collections import Counter

LOGS_FILE  = "usage_logs.csv"
FIELDNAMES = [
    "date", "filename", "duration_min", "language",
    "speakers", "sentiment", "status", "filesize_kb", "summary_snippet",
]

SENTIMENT_EMOJI = {"Positive": "😊", "Neutral": "😐", "Negative": "😟"}
SENTIMENT_COLOR = {"Positive": "#10b981", "Neutral": "#f59e0b", "Negative": "#ef4444"}

# ─────────────────────────────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────────────────────────────

def _detect_sentiment(text: str) -> str:
    """Lightweight keyword-based sentiment score on summary text."""
    t = text.lower()
    pos = sum(1 for w in [
        "agreed", "achieved", "success", "resolved", "progress", "completed",
        "decision", "productive", "excellent", "approved", "aligned", "positive",
        "improvement", "milestone", "accomplished", "effective", "great", "well",
    ] if w in t)
    neg = sum(1 for w in [
        "issue", "problem", "failed", "conflict", "disagreement", "blocked",
        "delay", "concern", "risk", "challenge", "negative", "escalate",
        "miss", "overdue", "urgent", "critical", "error", "difficult",
    ] if w in t)
    if pos > neg + 1:  return "Positive"
    if neg > pos + 1:  return "Negative"
    return "Neutral"


def log_meeting(
    filename:          str,
    duration_seconds:  float,
    language:          str,
    speakers_detected: int,
    summary:           "str | None",
    status:            str,
    filesize_bytes:    int,
) -> None:
    """Append one meeting record to usage_logs.csv."""
    row = {
        "date":           datetime.now().strftime("%Y-%m-%d"),
        "filename":       filename,
        "duration_min":   round(duration_seconds / 60, 2),
        "language":       language,
        "speakers":       speakers_detected,
        "sentiment":      _detect_sentiment(summary) if summary else "Neutral",
        "status":         status,
        "filesize_kb":    round(filesize_bytes / 1024, 2),
        "summary_snippet":(summary[:120] + "…") if summary and len(summary) > 120 else (summary or ""),
    }
    need_header = not os.path.exists(LOGS_FILE)
    with open(LOGS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if need_header:
            writer.writeheader()
        writer.writerow(row)


def load_logs() -> pd.DataFrame:
    """Return all meeting records as a DataFrame; empty frame if no logs yet."""
    if not os.path.exists(LOGS_FILE):
        return pd.DataFrame(columns=FIELDNAMES)
    try:
        df = pd.read_csv(LOGS_FILE, encoding="utf-8")
        df["duration_min"] = pd.to_numeric(df["duration_min"], errors="coerce").fillna(0)
        df["speakers"]     = pd.to_numeric(df["speakers"],     errors="coerce").fillna(1).astype(int)
        df["filesize_kb"]  = pd.to_numeric(df["filesize_kb"],  errors="coerce").fillna(0)
        df["date"]         = pd.to_datetime(df["date"],        errors="coerce")
        return df
    except Exception:
        return pd.DataFrame(columns=FIELDNAMES)


# ─────────────────────────────────────────────────────────────────────────────
# Page renderer
# ─────────────────────────────────────────────────────────────────────────────

def render_analytics_page():
    """Full Usage Analytics dashboard — glassmorphism style."""

    # ── Page CSS ──────────────────────────────────────────────────────
    st.markdown("""
    <style>
    /* Metric cards */
    .vx-metric-card {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 20px;
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        padding: 24px 16px 18px;
        text-align: center;
        box-shadow: 0 4px 24px rgba(0,0,0,0.28);
        height: 140px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .vx-metric-icon  { font-size: 1.9rem; margin-bottom: 6px; line-height: 1; }
    .vx-metric-value {
        font-size: 2rem; font-weight: 900;
        background: linear-gradient(135deg,#a5b4fc,#c4b5fd);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        line-height: 1; margin-bottom: 4px;
    }
    .vx-metric-label { font-size: 0.72rem; color: #9ca3af; text-transform: uppercase; letter-spacing: 1.2px; }

    /* Chart wrapper */
    .vx-chart-card {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 20px;
        backdrop-filter: blur(16px);
        padding: 22px 22px 14px;
        box-shadow: 0 4px 24px rgba(0,0,0,0.24);
        margin-bottom: 20px;
    }
    .vx-chart-title {
        font-size: 0.80rem; font-weight: 700; color: #818cf8;
        text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 14px;
    }

    /* Sentiment badges */
    .vx-badge {
        display: inline-block; border-radius: 999px;
        padding: 4px 14px; font-size: 0.78rem; font-weight: 600; margin: 3px 2px;
    }

    /* Empty state */
    .vx-empty { text-align:center; padding:60px 20px; color:#6b7280; }
    .vx-empty .ei { font-size:3.5rem; margin-bottom:14px; }
    .vx-empty h3  { color:#9ca3af; font-size:1.1rem; margin-bottom:6px; }
    .vx-empty p   { font-size:0.85rem; color:#6b7280; }

    /* Table container */
    .vx-table-card {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 20px;
        backdrop-filter: blur(16px);
        padding: 22px;
        box-shadow: 0 4px 24px rgba(0,0,0,0.24);
    }
    </style>
    """, unsafe_allow_html=True)

    # ── Page header ───────────────────────────────────────────────────
    col_back, col_title = st.columns([1, 7])
    with col_back:
        if st.button("← Dashboard", use_container_width=True, key="analytics_back"):
            st.session_state.current_view = "dashboard"
            st.rerun()
    with col_title:
        st.markdown(
            "<h2 style='color:#f9fafb; margin:0; padding-top:6px;'>📊 Usage Analytics</h2>",
            unsafe_allow_html=True,
        )

    df = load_logs()

    # ── Empty state ────────────────────────────────────────────────────
    if df.empty:
        st.markdown("""
        <div class='vx-empty'>
            <div class='ei'>📊</div>
            <h3>No meetings analyzed yet</h3>
            <p>Upload and process your first meeting recording to start seeing analytics here.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    completed = df[df["status"] == "Completed"]

    # ── Compute aggregate metrics ─────────────────────────────────────
    total_meetings     = len(df)
    total_dur_min      = completed["duration_min"].sum()
    total_dur_hr       = round(total_dur_min / 60, 1)
    time_saved_hr      = round(total_dur_hr * 4, 1)
    storage_mb         = round(completed["filesize_kb"].sum() / 1024, 2)
    storage_pct        = min(round(storage_mb / (1024) * 100, 1), 100)   # 1 GB limit

    # ── 4 Metric cards ────────────────────────────────────────────────
    st.markdown("<div style='margin:14px 0 20px;'></div>", unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)

    def _card(col, icon, value, label):
        with col:
            st.markdown(f"""
            <div class='vx-metric-card'>
                <div class='vx-metric-icon'>{icon}</div>
                <div class='vx-metric-value'>{value}</div>
                <div class='vx-metric-label'>{label}</div>
            </div>""", unsafe_allow_html=True)

    _card(m1, "🎙️", total_meetings,          "Meetings Transcribed")
    _card(m2, "⏱️", f"{total_dur_hr}h",       "Total Audio Duration")
    _card(m3, "🚀", f"{time_saved_hr}h",      "Est. Time Saved  (4×)")
    _card(m4, "💾", f"{storage_mb} MB",       f"Storage  ({storage_pct}% of 1 GB)")

    st.markdown("<div style='margin-top:28px;'></div>", unsafe_allow_html=True)

    # ── Row 1: Activity chart + Language distribution ─────────────────
    ch1, ch2 = st.columns([3, 2])

    with ch1:
        st.markdown("<div class='vx-chart-card'>", unsafe_allow_html=True)
        st.markdown("<div class='vx-chart-title'>📅  Meetings Over Time</div>", unsafe_allow_html=True)
        if not completed.empty and completed["date"].notna().any():
            activity = (
                completed
                .assign(day=completed["date"].dt.strftime("%Y-%m-%d"))
                .groupby("day").size()
                .reset_index(name="Meetings")
                .set_index("day")
                .rename_axis("Date")
            )
            st.bar_chart(activity, height=210, color="#6366f1")
        else:
            st.caption("No date data yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with ch2:
        st.markdown("<div class='vx-chart-card'>", unsafe_allow_html=True)
        st.markdown("<div class='vx-chart-title'>🌐  Language Distribution</div>", unsafe_allow_html=True)
        if not completed.empty and "language" in completed.columns:
            lang_series = completed["language"].value_counts()
            st.bar_chart(lang_series, height=210, color="#8b5cf6")
        else:
            st.caption("No language data yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ── Row 2: Speaker distribution + Sentiment trend ─────────────────
    ch3, ch4 = st.columns([1, 2])

    with ch3:
        st.markdown("<div class='vx-chart-card'>", unsafe_allow_html=True)
        st.markdown("<div class='vx-chart-title'>🎤  Speakers per Meeting</div>", unsafe_allow_html=True)
        if not completed.empty:
            spk = (
                completed["speakers"]
                .value_counts()
                .sort_index()
                .rename_axis("Speakers")
                .rename("Count")
            )
            st.bar_chart(spk, height=180, color="#a78bfa")
            avg_spk = round(completed["speakers"].mean(), 1)
            st.caption(f"Avg speakers / meeting: **{avg_spk}**")
        else:
            st.caption("No data yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with ch4:
        st.markdown("<div class='vx-chart-card'>", unsafe_allow_html=True)
        st.markdown("<div class='vx-chart-title'>💬  Meeting Sentiment Trend  (last 10)</div>", unsafe_allow_html=True)

        if not completed.empty and "sentiment" in completed.columns:
            last10 = completed.tail(10)

            # Badge row
            badges = []
            for _, row in last10.iterrows():
                s      = row.get("sentiment", "Neutral")
                clr    = SENTIMENT_COLOR.get(s, "#6b7280")
                emoji  = SENTIMENT_EMOJI.get(s, "😐")
                badges.append(
                    f"<span class='vx-badge' style='background:{clr}20;"
                    f" color:{clr}; border:1px solid {clr}44;'>{emoji} {s}</span>"
                )
            st.markdown("".join(badges), unsafe_allow_html=True)
            st.markdown("<div style='margin-top:14px'></div>", unsafe_allow_html=True)

            # Sentiment summary bar chart
            sent_counts = last10["sentiment"].value_counts()
            sent_df = pd.DataFrame({"Count": sent_counts}).rename_axis("Sentiment")
            st.bar_chart(sent_df, height=130, color="#10b981")

            # Totals across all meetings
            all_sent = completed["sentiment"].value_counts()
            parts = [
                f"{SENTIMENT_EMOJI.get(k, '')} **{k}**: {v}"
                for k, v in all_sent.items()
            ]
            st.caption("All-time: " + "  ·  ".join(parts))
        else:
            st.caption("Process more meetings to see sentiment trends.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ── File History Table ────────────────────────────────────────────
    st.markdown("<div style='margin-top:8px;'></div>", unsafe_allow_html=True)
    st.markdown("<div class='vx-table-card'>", unsafe_allow_html=True)
    st.markdown("<div class='vx-chart-title'>📂  Meeting History</div>", unsafe_allow_html=True)

    # Search bar
    search = st.text_input(
        "search",
        placeholder="🔍  Search by filename or language…",
        label_visibility="collapsed",
        key="analytics_search",
    )

    display_df = df.copy()
    display_df["date_str"] = display_df["date"].dt.strftime("%Y-%m-%d")

    if search:
        mask = (
            display_df["filename"].astype(str).str.contains(search, case=False, na=False)
            | display_df["language"].astype(str).str.contains(search, case=False, na=False)
            | display_df["sentiment"].astype(str).str.contains(search, case=False, na=False)
        )
        display_df = display_df[mask]

    table_df = (
        display_df[["date_str", "filename", "duration_min", "language",
                     "speakers", "sentiment", "status"]]
        .rename(columns={
            "date_str":    "Date",
            "filename":    "File Name",
            "duration_min":"Duration (min)",
            "language":    "Language",
            "speakers":    "Speakers",
            "sentiment":   "Sentiment",
            "status":      "Status",
        })
        .sort_values("Date", ascending=False)
    )

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Duration (min)": st.column_config.NumberColumn(format="%.1f min"),
            "Speakers":       st.column_config.NumberColumn(format="%d"),
            "Status": st.column_config.TextColumn(),
        },
    )
    st.caption(f"Showing {len(table_df)} of {len(df)} total records.")
    st.markdown("</div>", unsafe_allow_html=True)
