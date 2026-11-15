
import logging
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from stt_service import transcribe_persian_audio


# ==========================================
# 1. Application configuration
# ==========================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Reflecta STT API",
    description="Persian Voice-to-Text Service",
    version="1.0.0"
)


# ==========================================
# 2. CORS configuration
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ==========================================
# 3. Audio file configuration
# ==========================================

ALLOWED_EXTENSIONS = {
    ".webm",
    ".mp4",
    ".m4a",
    ".mp3",
    ".wav",
    ".ogg"
}

MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024


# ==========================================
# 4. Health check endpoint
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "ok",
        "service": "reflecta-stt"
    }


# ==========================================
# 5. Speech-to-Text endpoint
# ==========================================

@app.post("/api/stt/transcribe")
def transcribe_audio(file: UploadFile = File(...)):

    temp_path = None

    try:

        # Check file extension
        extension = Path(file.filename or "").suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported audio file format."
            )

        # Read uploaded audio (maximum allowed size + 1 byte)
        audio_bytes = file.file.read(
            MAX_FILE_SIZE_BYTES + 1
        )

        # Check empty file
        if not audio_bytes:
            raise HTTPException(
                status_code=400,
                detail="Audio file is empty."
            )

        # Check maximum file size
        if len(audio_bytes) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Audio file exceeds 20 MB."
            )

        # Save audio temporarily
        with tempfile.NamedTemporaryFile(
            mode="wb",
            delete=False,
            suffix=extension
        ) as temp_file:

            temp_path = Path(temp_file.name)
            temp_file.write(audio_bytes)

        # Call independent STT service
        recognized_text = transcribe_persian_audio(
            str(temp_path)
        )

        # Return recognized text
        return {
            "text": recognized_text
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Speech-to-text processing failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Speech-to-text service failed. "
                "Please check the server logs."
            )
        )

    finally:

        # Delete temporary audio file
        try:

            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        except OSError:

            logger.exception(
                "Could not delete temporary audio file."
            )

        finally:

            # Always close uploaded file
            file.file.close()
