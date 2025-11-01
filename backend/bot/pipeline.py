# backend/bot/pipeline.py
# pyright: reportMissingImports=false, reportCallIssue=false

from loguru import logger
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineTask, PipelineParams
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.transports.base_transport import BaseTransport

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.processors.filters.stt_mute_filter import (
    STTMuteFilter, STTMuteConfig, STTMuteStrategy  # type: ignore[reportMissingImports]
)

from bot.llm_google import build_llm
from bot.tts_sarvam import build_tts
from bot.stt_sarvam import SarvamSTTService
from bot.config import SAMPLE_RATE
from pipecat.observers.loggers.transcription_log_observer import (  # type: ignore[reportMissingImports]
    TranscriptionLogObserver,
)


async def build_task(transport: BaseTransport) -> PipelineTask:
    llm, context = build_llm()

    stt = SarvamSTTService()                 # segmented HTTP STT (needs VAD → use -t local)
    tts = await build_tts(websocket=False)   # HTTP TTS with safe defaults

    stt_mute = STTMuteFilter(
        config=STTMuteConfig(strategies={STTMuteStrategy.MUTE_UNTIL_FIRST_BOT_COMPLETE})
    )

    context_aggs = llm.create_context_aggregator(context)

    pipeline = Pipeline([
        transport.input(),
        stt_mute,
        stt,
        context_aggs.user(),
        llm,
        tts,
        transport.output(),
    ])

    params = PipelineParams(
        vad_analyzer=SileroVADAnalyzer(
            sample_rate=SAMPLE_RATE,
            params=VADParams(min_speech_duration=0.25, min_silence_duration=0.5),
        ),
        allow_interruptions=True,
        enable_metrics=True,
    )

    task = PipelineTask(pipeline, params=params)
    task.add_observer(TranscriptionLogObserver())

    @transport.event_handler("on_client_connected")
    async def on_client_connected(_transport, _client):
        greeting = "Hi, this is Meera from Miles Education. Is this a good time to talk?"
        context.add_message({"role": "assistant", "content": greeting})
        await task.queue_frames([TTSSpeakFrame(greeting)])

    return task
