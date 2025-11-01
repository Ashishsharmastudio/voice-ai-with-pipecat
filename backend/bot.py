import os, sys
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

from pipecat.runner.run import main
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams

# load env early from the backend directory
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

from bot.pipeline import build_task
from pipecat.pipeline.runner import PipelineRunner

def _daily_params():
    # Lazy import so Daily SDK is only needed if you actually run: python bot.py -t daily
    DailyParams = __import__(
        "pipecat.transports.daily.transport",
        fromlist=["DailyParams"]
    ).DailyParams
    return DailyParams(audio_out_enabled=True)

# Only the selected transport is imported/instantiated
transport_params = {
    "webrtc":  lambda: TransportParams(audio_out_enabled=True),      # SmallWebRTCTransport
    "twilio":  lambda: FastAPIWebsocketParams(audio_out_enabled=True),
    "daily":   _daily_params,                                        # requires daily-python if used
}

async def bot(runner_args: RunnerArguments):
    transport = await create_transport(runner_args, transport_params)
    task = await build_task(transport)
    runner = PipelineRunner(handle_sigint=runner_args.handle_sigint)
    await runner.run(task)

if __name__ == "__main__":
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    main()
