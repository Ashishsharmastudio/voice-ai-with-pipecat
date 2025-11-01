# pyright: reportMissingImports=false, reportCallIssue=false
from loguru import logger

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineTask, PipelineParams

from pipecat.frames.frames import LLMRunFrame, LLMMessagesAppendFrame, TextFrame
from pipecat.transports.base_transport import BaseTransport

from bot.llm_google import build_llm
from bot.tts_sarvam import build_tts
from bot.stt_sarvam import SarvamSTTService


# Log transcripts for QA/latency tuning
from pipecat.observers.loggers.transcription_log_observer import (  # type: ignore[reportMissingImports]
    TranscriptionLogObserver,
)


async def build_task(transport: BaseTransport) -> PipelineTask:
    llm, context = build_llm()

    # Keep ctor simple — runtime is correct; Pyright stubs can lag.
    stt = SarvamSTTService()  # type: ignore[call-arg]
    tts = await build_tts(websocket=True)


    # Context aggregators from the Google adapter
    context_aggs = llm.create_context_aggregator(context)

    pipeline = Pipeline([
        transport.input(),        # mic in            
        stt,                      # Sarvam STT
        context_aggs.user(),      # user text → LLM context
        llm,                      # Gemini 2.5 Flash-Lite (preview)
        tts,                      # Sarvam TTS
        transport.output(),       # audio out
        # (assistant aggregator removed to satisfy Pyright on older stubs)
    ])

    params = PipelineParams(
        allow_interruptions=True,
        enable_metrics=True,
    )

    task = PipelineTask(pipeline, params=params)
    task.add_observer(TranscriptionLogObserver())

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        # Seed the conversation with a friendly assistant line so contents aren't empty.
        greeting = TextFrame(
            # Pipecat treats this as assistant content when it goes through the LLM stage
            text="Hi, this is Meera from Miles Education. Is this a good time to talk?"
        )
        await task.queue_frames([greeting, LLMRunFrame()])

    return task
