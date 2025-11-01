# backend/bot.py
import sys
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# Load env from backend/.env
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

from pipecat.runner.run import main
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport

# Only import base types at module load; heavy/optional bits are imported lazily
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams

from bot.pipeline import build_task
from pipecat.pipeline.runner import PipelineRunner


def _daily_params():
    DailyParams = __import__(
        "pipecat.transports.daily.transport", fromlist=["DailyParams"]
    ).DailyParams
    return DailyParams(audio_out_enabled=True)


def _local_params():
    # Lazy import to avoid pulling local audio deps unless you actually choose -t local
    LocalAudioTransportParams = __import__(
        "pipecat.transports.local.audio", fromlist=["LocalAudioTransportParams"]
    ).LocalAudioTransportParams
    SileroVADAnalyzer = __import__(
        "pipecat.audio.vad.silero", fromlist=["SileroVADAnalyzer"]
    ).SileroVADAnalyzer

    return LocalAudioTransportParams(
        audio_in_enabled=True,
        audio_out_enabled=True,
        vad_analyzer=SileroVADAnalyzer(),  # ← real VAD segmentation for Sarvam HTTP STT
    )


# Map CLI -t <transport>
transport_params = {
    "local": _local_params,                                        # ✅ use this for Sarvam HTTP + VAD
    "webrtc": lambda: TransportParams(audio_out_enabled=True),     # Small WebRTC (no VAD segmentation for segmented STT)
    "twilio": lambda: FastAPIWebsocketParams(audio_out_enabled=True),
    "daily": _daily_params,
}


async def bot(runner_args: RunnerArguments):
    transport = await create_transport(runner_args, transport_params)
    logger.info("Transport created: %s", transport.__class__.__name__)

    # Build pipeline
    task = await build_task(transport)

    runner = PipelineRunner(handle_sigint=runner_args.handle_sigint)
    await runner.run(task)


if __name__ == "__main__":
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    # Use "-t local" for Sarvam HTTP + VAD. Examples:
    #   python bot.py -t local
    #   python bot.py -t webrtc
    main()
