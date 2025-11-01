import os

def require_env(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"{name} missing")
    return val

LANGUAGE_CODE = os.getenv("LANGUAGE_CODE", "en-IN")
SAMPLE_RATE = int(os.getenv("SAMPLE_RATE", "16000"))

# Sarvam
SARVAM_API_KEY = require_env("SARVAM_API_KEY")
SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saarika:v2.5")
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")
SARVAM_TTS_VOICE = os.getenv("SARVAM_TTS_VOICE", "anushka")

# Google LLM (Gemini)
GOOGLE_API_KEY = require_env("GOOGLE_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite-preview-09-2025")
