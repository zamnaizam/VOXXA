# 🎙️ Voxxa Pro - Smart Meeting Transcriber & AI Insights
Voxxa Pro is a modern, stream-lined Streamlit application designed to convert meeting recordings into structured transcripts and high-quality AI intelligence. By leveraging state-of-the-art speech-to-text models and generative AI, Voxxa automates the extraction of key meeting elements, letting you focus on the conversation.
---
## 🚀 Key Features
- **🔐 User Authentication**: Secure login and sign-up portals with local session validation.
- **🎙️ Advanced Audio Transcription**: Uses **Deepgram Nova-3** API for fast, cloud-based transcription with precise multi-speaker diarization and timestamping.
- **🎛️ Local Offline Fallback**: Features built-in local transcription support using **OpenAI Whisper (base)** model.
- **🧠 Generative AI Summarization**: Integrates **Google Gemini 3.5 Flash** (via the new `google-genai` SDK) to analyze transcripts and extract:
  - Concise executive summaries
  - Key discussion points
  - Action items with responsible parties
- **📊 Interactive Dashboard**: Clean, responsive layout to read transcripts side-by-side with AI-generated reports.
- **📥 Report Exporting**: One-click download of the generated markdown reports.
---

## 🛠️ Installation & Setup
### 1. Prerequisites
Ensure you have Python 3.8+ installed on your system.
### 2. Clone the Repository
```bash
git clone <your-repository-url>
cd voxxa_project
```
### 3. Set Up a Virtual Environment
Create and activate a virtual environment to isolate the package installations:
```bash
# Create environment
python -m venv .venv
# Activate on Windows (cmd/powershell):
.venv\Scripts\activate
```
### 4. Install Dependencies
Install all required libraries using `pip`:
```bash
pip install -r requirements.txt
```
### 5. API Keys Configuration
Voxxa utilizes Deepgram and Google Gemini for transcription and analysis. Please configure your keys inside the source code (or refactor to use an environment variable `.env` file):
- **Deepgram API Key**: Configured in `DEEPGRAM_API_KEY` inside [utils.py]
- **Gemini API Key**: Set inside [summarizer.py]
---
## 🖥️ Running the Application
Once setup is complete, start the application from your terminal:
```bash
streamlit run app.py
```
Open the local URL displayed in the terminal (usually `http://localhost:8501`) in your web browser. 
### 🔑 Default Credentials
- **Username**: `admin`
- **Password**: `voxxa2026`
*(You can also register a new user directly in the UI)*
