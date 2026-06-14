import httpx
import json
import os

# --- CONFIGURATION ---
DEEPGRAM_API_KEY = "c86ddad40e3f804736c5efc38e575188a84045a5"

# Maps UI language labels → Deepgram language codes
LANGUAGE_MAP = {
    "English - US":       "en-US",
    "English - UK":       "en-GB",
    "Malayalam":          "ml",
    "Hindi":              "hi",
    "Tamil":              "ta",
    "Arabic":             "ar",
    "Spanish":            "es",
    "French":             "fr",
    "German":             "de",
    "Japanese":           "ja",
    "Chinese - Mandarin": "zh-CN",
}
# ---------------------

def save_transcript(text):
    filename = "meeting_transcript.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)
    return filename

def format_time(seconds):
    """Converts seconds to M:SS format."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins}:{secs:02d}"

def process_meeting_data(audio_path="temp.mp3", language="English - US", diarize=True):
    lang_code = LANGUAGE_MAP.get(language, "en-US")
    print(f"...Sending {audio_path} to Deepgram Cloud (lang={lang_code}, diarize={diarize})...")

    # Default metadata returned on every code path (including errors)
    _meta = {"duration_seconds": 0.0, "speakers_detected": 1}

    # Build URL params — omit diarize-related params entirely when disabled
    params = [
        "model=nova-3",
        f"language={lang_code}",
        "utterances=true",
        "paragraphs=true",
        "punctuate=true",
        "smart_format=true",
    ]
    if diarize:
        params += [
            "diarize=true",
            "diarize_version=latest",
            "diarize_speaker_count=6",
        ]

    url = "https://api.deepgram.com/v1/listen?" + "&".join(params)

    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "audio/mpeg"
    }

    try:
        if not os.path.exists(audio_path):
            return "❌ Error: Audio file not found.", _meta

        with open(audio_path, "rb") as audio_file:
            response = httpx.post(url, headers=headers, data=audio_file, timeout=60.0)

        if response.status_code == 401:
            return "❌ Error: Invalid API Key.", _meta

        response.raise_for_status()
        data = response.json()

        output_text = ""
        results = data.get("results", {})

        # Pull audio duration from Deepgram metadata
        _meta["duration_seconds"] = float(data.get("metadata", {}).get("duration", 0))

        if diarize and "utterances" in results:
            # ── Diarized path: one block per speaker utterance ──
            utterances = results["utterances"]
            unique_speaker_ids = set(u.get("speaker", 0) for u in utterances)
            _meta["speakers_detected"] = len(unique_speaker_ids)
            prev_speaker = None
            block_start  = None
            block_text   = ""

            for utterance in utterances:
                speaker   = utterance.get("speaker", 0) + 1
                text      = utterance["transcript"]
                timestamp = format_time(utterance["start"])

                if speaker == prev_speaker:
                    # Same speaker — append to current block
                    block_text += " " + text
                else:
                    # Speaker changed — flush previous block
                    if prev_speaker is not None:
                        output_text += f"**[{block_start}] Speaker {prev_speaker}**: {block_text}\n\n"
                    block_start  = timestamp
                    block_text   = text
                    prev_speaker = speaker

            # Flush the final block
            if prev_speaker is not None:
                output_text += f"**[{block_start}] Speaker {prev_speaker}**: {block_text}\n\n"
        else:
            # ── Non-diarized path: use the full plain transcript ──
            _meta["speakers_detected"] = 1
            channels = results.get("channels", [])
            if channels:
                alt = channels[0].get("alternatives", [])
                if alt:
                    output_text = alt[0].get("transcript", "⚠️ No transcript returned.")
                else:
                    output_text = "⚠️ No alternatives in response."
            else:
                output_text = "⚠️ No channels in response."

        final_text = output_text if output_text else "⚠️ Empty transcript returned."
        return final_text, _meta

    except Exception as e:
        return f"❌ API Error: {str(e)}", _meta


# ───────────────────────────────────────────────────────────────────────
# Export helpers
# ───────────────────────────────────────────────────────────────────────

import re
import textwrap
import unicodedata
from datetime import datetime


def _strip_markdown(text: str) -> str:
    """Remove basic markdown so the .txt export is clean and human-readable."""
    # Bold / italic
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*',     r'\1', text)
    text = re.sub(r'__(.+?)__',     r'\1', text)
    text = re.sub(r'_(.+?)_',       r'\1', text)
    # Inline code
    text = re.sub(r'`(.+?)`',       r'\1', text)
    # Headers
    text = re.sub(r'^#{1,6}\s+',  '',  text, flags=re.MULTILINE)
    return text


def _pdf_safe_text(text: str) -> str:
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2022": "-",
        "\u00a0": " ",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = unicodedata.normalize("NFKD", text)
    return text.encode("cp1252", errors="replace").decode("cp1252")


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_pdf_text(text: str, font_size: int, page_width: int, margin: int) -> list[str]:
    max_chars = max(24, int((page_width - (margin * 2)) / (font_size * 0.52)))
    wrapped = []
    for raw_line in text.splitlines() or [""]:
        line = raw_line.strip()
        if not line:
            wrapped.append("")
            continue
        wrapped.extend(textwrap.wrap(line, width=max_chars, break_long_words=False) or [""])
    return wrapped


def _build_pdf(title: str, sections: list[tuple[str, str]]) -> bytes:
    page_width, page_height = 612, 792
    margin = 54
    top_y = page_height - margin
    bottom_y = margin
    pages = []
    current = []
    y = top_y

    def add_line(text: str, size: int = 10, leading: int = 14, x: int = margin) -> None:
        nonlocal current, y
        if y < bottom_y:
            pages.append(current)
            current = []
            y = top_y
        current.append(f"BT /F1 {size} Tf {x} {y} Td ({_pdf_escape(_pdf_safe_text(text))}) Tj ET")
        y -= leading

    def add_wrapped(text: str, size: int = 10, leading: int = 14) -> None:
        for line in _wrap_pdf_text(text, size, page_width, margin):
            add_line(line, size=size, leading=leading)

    add_line(title, size=18, leading=26)
    add_line(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", size=9, leading=22)
    add_line("-" * 86, size=9, leading=18)

    for heading, text in sections:
        add_line("", size=10, leading=8)
        add_wrapped(heading.upper(), size=13, leading=18)
        plain = _strip_markdown(text or "").strip()
        for block in re.split(r"\n\s*\n", plain):
            block = block.strip()
            if not block:
                continue
            add_wrapped(block, size=10, leading=15)
            add_line("", size=10, leading=6)

    if current:
        pages.append(current)

    objects = []
    page_count = len(pages)
    font_obj = 3 + (page_count * 2)
    kids = " ".join(f"{3 + (i * 2)} 0 R" for i in range(page_count))
    objects.append("<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>")

    for i, lines in enumerate(pages):
        page_obj = 3 + (i * 2)
        content_obj = page_obj + 1
        stream = "\n".join(lines)
        stream_bytes = stream.encode("cp1252", errors="replace")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_obj} 0 R >> >> /Contents {content_obj} 0 R >>"
        )
        objects.append(f"<< /Length {len(stream_bytes)} >>\nstream\n{stream}\nendstream")

    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")

    pdf = "%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf.encode("cp1252", errors="replace")))
        pdf += f"{index} 0 obj\n{obj}\nendobj\n"

    xref_pos = len(pdf.encode("cp1252", errors="replace"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF"
    return pdf.encode("cp1252", errors="replace")


def build_transcript_txt(transcript: str) -> bytes:
    """
    Returns a UTF-8 encoded .txt of the diarized transcript.
    Markdown bold markers (used for speaker labels) are preserved
    in a readable [HH:MM] Speaker N: format.
    """
    lines = []
    lines.append("VOXXA — MEETING TRANSCRIPT")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 60)
    lines.append("")
    # Replace markdown bold around speaker tags with plain text
    plain = re.sub(r'\*\*(.+?)\*\*', r'\1', transcript)
    lines.append(plain.strip())
    return "\n".join(lines).encode("utf-8")


def build_summary_txt(summary: str) -> bytes:
    """Returns a UTF-8 encoded .txt of the AI summary only."""
    lines = []
    lines.append("VOXXA — AI MEETING SUMMARY")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 60)
    lines.append("")
    lines.append(_strip_markdown(summary).strip())
    return "\n".join(lines).encode("utf-8")


def build_combined_txt(transcript: str, summary: str | None) -> tuple[bytes, str]:
    """
    Assembles a complete meeting intelligence report.
    Returns (file_bytes, filename).
    """
    date_str  = datetime.now().strftime("%Y-%m-%d")
    time_str  = datetime.now().strftime("%H:%M")
    filename  = f"Voxxa_Meeting_Report_{date_str}.txt"

    lines = []
    lines.append("╔" + "═" * 58 + "╗")
    lines.append("║  VOXXA — COMPLETE MEETING INTELLIGENCE REPORT" + " " * 11 + "║")
    lines.append("║  " + f"Date: {date_str}  |  Time: {time_str}".ljust(56) + "║")
    lines.append("╚" + "═" * 58 + "╝")
    lines.append("")

    if summary:
        lines.append("─── AI EXECUTIVE SUMMARY ───".center(60, "-"))
        lines.append("")
        lines.append(_strip_markdown(summary).strip())
        lines.append("")

    lines.append("─── FULL DIARIZED TRANSCRIPT ───".center(60, "-"))
    lines.append("")
    plain_transcript = re.sub(r'\*\*(.+?)\*\*', r'\1', transcript)
    lines.append(plain_transcript.strip())
    lines.append("")
    lines.append("─" * 60)
    lines.append("Report generated by Voxxa AI — voxxa.app")

    return "\n".join(lines).encode("utf-8"), filename


def build_transcript_pdf(transcript: str) -> bytes:
    """Returns a PDF of the diarized transcript."""
    plain_transcript = re.sub(r'\*\*(.+?)\*\*', r'\1', transcript)
    return _build_pdf("VOXXA - Meeting Transcript", [("Full Diarized Transcript", plain_transcript)])


def build_summary_pdf(summary: str) -> bytes:
    """Returns a PDF of the AI summary only."""
    return _build_pdf("VOXXA - AI Meeting Summary", [("AI Executive Summary", summary)])


def build_combined_pdf(transcript: str, summary: str | None) -> tuple[bytes, str]:
    """Returns (PDF bytes, filename) for the complete meeting report."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"Voxxa_Meeting_Report_{date_str}.pdf"
    plain_transcript = re.sub(r'\*\*(.+?)\*\*', r'\1', transcript)

    sections = []
    if summary:
        sections.append(("AI Executive Summary", summary))
    sections.append(("Full Diarized Transcript", plain_transcript))

    return _build_pdf("VOXXA - Complete Meeting Intelligence Report", sections), filename
