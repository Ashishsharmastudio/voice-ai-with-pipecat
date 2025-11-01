# backend/bot/tts_sarvam.py
from aiohttp import ClientSession
from bot.config import SARVAM_API_KEY, SARVAM_TTS_MODEL, SARVAM_TTS_VOICE
from pipecat.services.sarvam.tts import SarvamTTSService, SarvamHttpTTSService


async def build_tts(websocket: bool = True):
    """
    - websocket=True  -> streaming TTS
    - websocket=False -> HTTP TTS using safe defaults (no params)
    """
    if websocket:
        return SarvamTTSService(
            api_key=SARVAM_API_KEY,
            model=SARVAM_TTS_MODEL,
            voice_id=SARVAM_TTS_VOICE,
        )

    session = ClientSession()
    return SarvamHttpTTSService(
        api_key=SARVAM_API_KEY,
        aiohttp_session=session,
        model=SARVAM_TTS_MODEL,
        voice_id=SARVAM_TTS_VOICE,
    )
