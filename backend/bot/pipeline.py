# pyright: reportMissingImports=false, reportCallIssue=false
from loguru import logger

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineTask, PipelineParams

from pipecat.frames.frames import LLMMessagesAppendFrame, TextFrame
from pipecat.transports.base_transport import BaseTransport

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.processors.filters.stt_mute_filter import (
    STTMuteFilter, 
    STTMuteConfig,
    STTMuteStrategy  # type: ignore[reportMissingImports]
)

from bot.llm_google import build_llm
from bot.tts_sarvam import build_tts
from bot.stt_sarvam import SarvamSTTService
from bot.config import SAMPLE_RATE

# Log transcripts for QA/latency tuning
from pipecat.observers.loggers.transcription_log_observer import (  # type: ignore[reportMissingImports]
    TranscriptionLogObserver,
)


async def build_task(transport: BaseTransport) -> PipelineTask:
    llm, context = build_llm()

    # STT with HTTP (requires VAD segmentation)
    stt = SarvamSTTService()  # type: ignore[call-arg]
    
    # TTS - match the mode in tts_sarvam.py (currently hardcoded to HTTP)
    tts = await build_tts(websocket=False)
    
    # Prevent bot from transcribing its own speech
    # Use TTS strategy: mute STT whenever TTS is speaking
    stt_mute = STTMuteFilter(
        config=STTMuteConfig(
            strategies={STTMuteStrategy.MUTE_UNTIL_FIRST_BOT_COMPLETE}
        )
    )

    # Context aggregators from the Google adapter
    context_aggs = llm.create_context_aggregator(context)

    pipeline = Pipeline([
        transport.input(),        # mic in
        stt_mute,                 # gate STT when TTS is speaking (prevents echo)
        stt,                      # Sarvam STT (HTTP)
        context_aggs.user(),      # user text → LLM context
        llm,                      # Gemini 2.5 Flash-Lite (preview)
        tts,                      # Sarvam TTS
        transport.output(),       # audio out
    ])

    # VAD configuration for speech segmentation
    params = PipelineParams(
        vad_analyzer=SileroVADAnalyzer(
            sample_rate=SAMPLE_RATE,
            params=VADParams(
                min_speech_duration=0.25,   # 250ms in seconds
                min_silence_duration=0.5    # 500ms in seconds
            )
        ),
        allow_interruptions=True,
        enable_metrics=True,
    )

    task = PipelineTask(pipeline, params=params)
    task.add_observer(TranscriptionLogObserver())

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        """
        Send greeting when client connects.
        Update context FIRST, then send the greeting text.
        """
        greeting = "Hi, this is Meera from Miles Education. Is this a good time to talk?"
        
        # Update LLM context with the greeting
        context.add_message({"role": "assistant", "content": greeting})
        
        # Now send the text to be spoken (context is already updated)
        await task.queue_frames([TextFrame(text=greeting)])

    return task