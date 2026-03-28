"""
Audio transcription service.

Uses OpenAI Whisper API when OPENAI_API_KEY is configured.
Falls back to a mock transcript for local testing without an API key.

Supported audio formats: mp3, mp4, mpeg, mpga, m4a, wav, webm
"""

from pathlib import Path

from app.config import settings
from app.utils.logger import setup_logging

logger = setup_logging("services.transcription")

SUPPORTED_FORMATS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm"}


async def transcribe(audio_path: Path) -> str:
    """
    Transcribe an audio file to text.

    If OPENAI_API_KEY is set → uses OpenAI Whisper API (whisper-1).
    If not set → returns a mock transcript so the pipeline can be tested locally.
    """
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    suffix = audio_path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format: {suffix}. Supported: {SUPPORTED_FORMATS}"
        )

    if settings.OPENAI_API_KEY:
        return await _transcribe_openai(audio_path)
    else:
        logger.warning(
            "OPENAI_API_KEY not set — returning mock transcript for testing. "
            "Set OPENAI_API_KEY in .env to enable real transcription."
        )
        return _mock_transcript(audio_path)


async def _transcribe_openai(audio_path: Path) -> str:
    """Call OpenAI Whisper API."""
    try:
        import openai
    except ImportError:
        raise RuntimeError("openai package not installed. Run: pip install openai")

    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    logger.info("Transcribing %s via OpenAI Whisper API", audio_path.name)
    with open(audio_path, "rb") as f:
        response = await client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="text",
        )

    transcript = str(response).strip()
    logger.info(
        "Transcription complete: %d chars from %s", len(transcript), audio_path.name
    )
    return transcript


def _mock_transcript(audio_path: Path) -> str:
    """
    Mock transcript for local testing without an OpenAI API key.
    Returns a realistic-looking action item so the pipeline can be exercised.
    """
    return (
        f"[Mock transcript of {audio_path.name}] "
        "Please send me the project status report by end of Friday. "
        "Also, can you schedule a call with the design team next week?"
    )
