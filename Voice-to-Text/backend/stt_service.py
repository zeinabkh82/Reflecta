
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# ==========================================
# 1. Load project configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("AVALAI_API_KEY")

BASE_URL = os.getenv(
    "BASE_URL",
    "https://api.avalai.ir/v1"
)

STT_MODEL = os.getenv(
    "STT_MODEL",
    "groq.whisper-large-v3-turbo"
)


# ==========================================
# 2. Validate configuration
# ==========================================

if not API_KEY:
    raise RuntimeError(
        "AVALAI_API_KEY was not found in .env"
    )


# ==========================================
# 3. Create AvalAI client
# ==========================================

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    timeout=90.0
)


# ==========================================
# 4. Persian Speech-to-Text function
# ==========================================

def transcribe_persian_audio(file_path: str) -> str:

    audio_path = Path(file_path)

    # Check file existence
    if not audio_path.is_file():
        raise FileNotFoundError(
            f"Audio file not found: {audio_path}"
        )

    # Check file size
    if audio_path.stat().st_size == 0:
        raise ValueError("Audio file is empty")

    if audio_path.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("Audio file exceeds 20 MB")

    # Send audio to AvalAI
    with audio_path.open("rb") as audio_file:

        response = client.audio.transcriptions.create(
            model=STT_MODEL,
            file=audio_file,
            language="fa",
            prompt=(
                "ژورنال روزانه فارسی محاوره‌ای؛ "
                "احساسات، استرس، دانشگاه، پروژه و خانواده."
            ),
        )

    # Extract recognized text
    recognized_text = response.text.strip()

    if not recognized_text:
        raise RuntimeError("No text was recognized")

    return recognized_text
