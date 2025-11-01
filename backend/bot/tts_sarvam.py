from aiohttp import ClientSession
from bot.config import SARVAM_API_KEY, SARVAM_TTS_MODEL, SARVAM_TTS_VOICE, LANGUAGE_CODE
from pipecat.transcriptions.language import Language
from pipecat.services.sarvam.tts import SarvamTTSService, SarvamHttpTTSService

async def build_tts(websocket=True):
    """
    Use Sarvam's streaming TTS for lowest latency.
    If you prefer HTTP batching, switch to SarvamHttpTTSService.
    """
    if websocket:
        tts = SarvamTTSService(
            api_key=SARVAM_API_KEY,
            model=SARVAM_TTS_MODEL,
            voice_id=SARVAM_TTS_VOICE,
            # You can set sample_rate=None to let service default; Pipecat will
            # resample for the transport if needed.
        )
    else:
        session = ClientSession()
        tts = SarvamHttpTTSService(
            api_key=SARVAM_API_KEY,
            aiohttp_session=session,
            model=SARVAM_TTS_MODEL,
            voice_id=SARVAM_TTS_VOICE,
            params=SarvamHttpTTSService.InputParams(language=Language.EN),
        )
    return tts
