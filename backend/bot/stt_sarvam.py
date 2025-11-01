from typing import AsyncGenerator, Any  # typing only
import base64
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
    Sarvam STT using HTTP (non-streaming) for simplicity.
    Emits a TranscriptionFrame per VAD segment.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._session = None

    # Base expects StartFrame here
    async def start(self, frame: StartFrame) -> None:
        await super().start(frame)
        import aiohttp
        self._session = aiohttp.ClientSession()
        logger.info(f"Sarvam STT started: model={SARVAM_STT_MODEL}, lang={LANGUAGE_CODE}")

    # Base expects EndFrame here
    async def stop(self, frame: EndFrame) -> None:
        await super().stop(frame)
        if self._session:
            await self._session.close()
            self._session = None

    # Base definition returns a coroutine that yields an AsyncGenerator[Frame, None].
    # In practice, an async generator here is fine; we silence the stub mismatch.
    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame, None]:  # type: ignore[override]
        """
        Called per VAD-bounded segment with WAV bytes.
        Yields TranscriptionFrame(s).
        """
        if not self._session:
            return

        try:
            url = "https://api.sarvam.ai/speech-to-text"
            headers = {
                "api-subscription-key": SARVAM_API_KEY,
                "Content-Type": "application/json",
            }
            payload = {
                "language_code": LANGUAGE_CODE,
                "model": SARVAM_STT_MODEL,
                "audio": base64.b64encode(audio).decode("utf-8"),
                "sample_rate": SAMPLE_RATE,
            }

            async with self._session.post(url, json=payload, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    # Accept either "transcript" or "text" key if API varies
                    text = (data.get("transcript") or data.get("text") or "").strip()
                    if text:
                        yield TranscriptionFrame(text=text, user_id="user", timestamp="")
                else:
                    body = await resp.text()
                    logger.error(f"Sarvam STT HTTP {resp.status}: {body}")
        except Exception as e:
            logger.exception(f"Sarvam STT exception: {e}")
