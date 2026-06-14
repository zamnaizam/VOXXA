import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)  # always use .env, overriding any stale system env vars

_GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1/models/"
    "gemini-2.5-flash:generateContent"
)

def generate_summary(transcript_text):
    """
    Generates AI summary using the Gemini REST API directly.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found. Add it to your .env file.")

    prompt = f"""Analyze the following meeting transcript.
1. Provide a concise executive summary.
2. List the key discussion points.
3. Identify all action items and the responsible parties.

Transcript:
{transcript_text}
"""

    response = requests.post(
        _GEMINI_URL,
        params={"key": api_key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )

    if not response.ok:
        raise RuntimeError(f"Gemini API error {response.status_code}: {response.text[:300]}")

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]
