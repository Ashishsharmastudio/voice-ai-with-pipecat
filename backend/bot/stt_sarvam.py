# pyright: reportMissingImports=false, reportIncompatibleMethodOverride=false
from typing import AsyncGenerator
import base64
import datetime
from loguru import logger

from bot.config import SARVAM_API_KEY, LANGUAGE_CODE, SAMPLE_RATE, SARVAM_STT_MODEL

from pipecat.services.stt_service import SegmentedSTTService
from pipecat.frames.frames import (
    Frame,
    StartFrame,
    EndFrame,
    TranscriptionFrame,
)


class SarvamSTTService(SegmentedSTTService):
    """
    Sarvam STT using simple HTTP API (no SDK required).
    SegmentedSTTService calls run_stt() with WAV bytes per VAD segment.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._session = None

    async def start(self, frame: StartFrame) -> None:
        """Initialize HTTP session"""
        await super().start(frame)
        import aiohttp
        self._session = aiohttp.ClientSession()
        logger.info(f"Sarvam STT started (HTTP): model={SARVAM_STT_MODEL}, lang={LANGUAGE_CODE}")

    async def stop(self, frame: EndFrame) -> None:
        """Cleanup session"""
        await super().stop(frame)
        if self._session:
            await self._session.close()
            self._session = None
        logger.info("Sarvam STT stopped")

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame, None]:  # type: ignore[override]
        """
        Called per VAD segment with WAV bytes.
        Uses Sarvam HTTP API (simpler than WebSocket).
        
        Args:
            audio: WAV-encoded audio bytes from VAD segment
            
        Yields:
            TranscriptionFrame with transcribed text
        """
        if not self._session:
            logger.warning("STT session not initialized")
            return

        try:
            # Encode audio to base64
            b64_audio = base64.b64encode(audio).decode("utf-8")
            
            # Call HTTP API
            url = "https://api.sarvam.ai/speech-to-text"
            headers = {
                "api-subscription-key": SARVAM_API_KEY,
                "Content-Type": "application/json",
            }
            payload = {
                "language_code": LANGUAGE_CODE,
                "model": SARVAM_STT_MODEL,
                "audio": b64_audio,
            }

            async with self._session.post(url, json=payload, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    # Sarvam returns {"transcript": "..."}
                    text = data.get("transcript", "").strip()
                    
                    if text:
                        timestamp = datetime.datetime.utcnow().isoformat()
                        yield TranscriptionFrame(
                            text=text,
                            user_id="user",
                            timestamp=timestamp
                        )
                        logger.debug(f"STT: {text}")
                else:
                    body = await resp.text()
                    logger.error(f"Sarvam STT HTTP {resp.status}: {body}")

        except Exception as e:
            logger.exception(f"Sarvam STT error: {e}")