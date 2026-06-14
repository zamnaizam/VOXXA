import whisper
import warnings
import os

# Suppress internal whisper warnings for a cleaner Streamlit console
warnings.filterwarnings("ignore", category=UserWarning, module='whisper')

# Load model ONCE at the module level to save time on every click
print("Loading Whisper model into memory...")
MODEL = whisper.load_model("base") 

def transcribe_audio(file_path):
    """
    Takes an audio file path (mp3/wav) and returns the text transcript.
    """
    if not os.path.exists(file_path):
        return "Error: Audio file not found."

    print(f"Transcribing {file_path}...")
    
    # Use the pre-loaded global model
    result = MODEL.transcribe(file_path)
    
    return result["text"]