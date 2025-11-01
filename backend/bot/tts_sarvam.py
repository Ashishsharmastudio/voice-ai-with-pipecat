from aiohttp import ClientSession
from bot.config import SARVAM_API_KEY, SARVAM_TTS_MODEL, SARVAM_TTS_VOICE
from pipecat.transcriptions.language import Language
from pipecat.services.sarvam.tts import SarvamTTSService, SarvamHttpTTSService

async def build_tts(websocket=True):
    """
    Use Sarvam's streaming TTS for lowest latency.
    If you prefer HTTP batching, switch to SarvamHttpTTSService.
    """
    websocket = False  # temporary: use HTTP TTS to avoid WS 403
    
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
        params=SarvamHttpTTSService.InputParams(),
    )
