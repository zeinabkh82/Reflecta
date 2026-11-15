
from pathlib import Path

from stt_service import transcribe_persian_audio


# Locate the backend directory
BASE_DIR = Path(__file__).resolve().parent

# Test audio file
AUDIO_FILE = BASE_DIR / "test.m4a"


def main():

    print("Starting Reflecta STT test...")
    
    print("Sending audio to AvalAI...")

    result = transcribe_persian_audio(str(AUDIO_FILE))

    print("\nTranscription completed successfully!")

    print("\nRecognized Persian text:")
    print(result)


if __name__ == "__main__":
    main()
