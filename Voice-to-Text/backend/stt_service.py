import mimetypes
import os
import time
from pathlib import Path
import json

import requests
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

STORAGE_URL = "https://api.metisai.ir/api/v1/storage"
BASE_URL = os.getenv(
    "BASE_URL", "https://platform-api.metisai.ir/api/v2"
).rstrip("/")
STT_MODEL = os.getenv("STT_MODEL", "scribe_v2")

MAX_FILE_SIZE = 20 * 1024 * 1024
POLL_INTERVAL = 2
POLL_TIMEOUT = 180


def _read_response(response: requests.Response, operation: str) -> dict:
    if not response.ok:
        raise RuntimeError(
            f"Metis {operation} failed (HTTP {response.status_code})."
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"Metis {operation} returned invalid JSON."
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected response from Metis during {operation}.")

    return data

def _extract_text(task: dict) -> str:
    raw = task.get("rawResponse")

    if isinstance(raw, str) and raw.strip():
        # متیس می‌تواند متن ساده یا یک پاسخ JSON را داخل رشته برگرداند.
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return raw.strip()

        if isinstance(raw, str) and raw.strip():
            return raw.strip()

    if isinstance(raw, dict):
        text = raw.get("text")
        if isinstance(text, str) and text.strip():
            return text.strip()

    parts = []
    for item in task.get("generations") or []:
        if not isinstance(item, dict):
            continue

        content = item.get("content")
        if isinstance(content, dict):
            content = content.get("text")

        if isinstance(content, str) and content.strip():
            parts.append(content.strip())

    if parts:
        return "\n".join(parts)

    raise RuntimeError("متن قابل خواندن در پاسخ متیس پیدا نشد.")

def transcribe_persian_audio(file_path: str) -> str:
    audio_path = Path(file_path)

    if not audio_path.is_file():
        raise FileNotFoundError("Audio file not found.")

    size = audio_path.stat().st_size
    if size == 0:
        raise ValueError("Audio file is empty.")
    if size > MAX_FILE_SIZE:
        raise ValueError("Audio file exceeds 20 MB.")

    api_key = os.getenv("METIS_API_KEY")
    if not api_key:
        raise RuntimeError("METIS_API_KEY is missing from backend/.env.")

    mime_type = mimetypes.guess_type(audio_path.name)[0]
    if not mime_type:
        mime_type = "application/octet-stream"

    with requests.Session() as session:
        session.headers.update({"Authorization": f"Bearer {api_key}"})

        # 1. Upload this recording and get its URL.
        with audio_path.open("rb") as audio_file:
            response = session.post(
                STORAGE_URL,
                files={"files": (audio_path.name, audio_file, mime_type)},
                timeout=(10, 90),
            )

        uploaded = _read_response(response, "upload")
        files = uploaded.get("files")
        if not isinstance(files, list) or not files or not isinstance(files[0], dict):
            raise RuntimeError("Metis upload response did not contain a file.")

        file_url = files[0].get("url")
        if not isinstance(file_url, str) or not file_url:
            raise RuntimeError("Metis upload response did not contain a file URL.")

        # 2. Start a transcription task. Submit it only once.
        response = session.post(
            f"{BASE_URL}/generate",
            json={
                "model": {"name": "elevenlabs", "model": STT_MODEL},
                "operation": "STT",
                "args": {
                    "file": file_url,
                    "language_code": "fas",
                    "tag_audio_events": False,
                    "diarize": False,
                },
            },
            timeout=(10, 30),
        )

        task = _read_response(response, "task creation")
        task_id = task.get("id")
        if not task_id:
            raise RuntimeError("Metis did not return a task ID.")

        # 3. Check the same task until the result is ready.
        deadline = time.monotonic() + POLL_TIMEOUT

        while True:
            status = task.get("status")

            if status == "COMPLETED":
                return _extract_text(task)

            if status in {"ERROR", "CANCELLED"}:
                raise RuntimeError(f"Metis transcription ended with status {status}.")

            if time.monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for Metis transcription.")

            time.sleep(POLL_INTERVAL)
            response = session.get(
                f"{BASE_URL}/generate/{task_id}",
                timeout=(10, 30),
            )
            task = _read_response(response, "task status")