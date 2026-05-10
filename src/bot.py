from deepgram.clients.listen.v1.websocket.options import LiveOptions
from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.network.small_webrtc import SmallWebRTCTransport
from pipecat.transports.network.webrtc_connection import IceServer, SmallWebRTCConnection
from src.config import TranslationConfig, build_translation_prompt
from src.incremental_translation import IncrementalTranslationProcessor
from src.settings import settings
from src.tts import ManagedElevenLabsTTSService

ice_servers = [IceServer(urls="stun:stun.l.google.com:19302")]

async def run_bot(webrtc_connection: SmallWebRTCConnection, config: TranslationConfig):
    logger.info("Bot initialized for translation config {}", config.id)
    stt = DeepgramSTTService(
        api_key=settings.deepgram_api_key,
        live_options=LiveOptions(
            language=config.source_language.value,
            model=settings.deepgram_stt_model,
            encoding="linear16",
            channels=1,
            interim_results=True,
            smart_format=True,
            punctuate=True,
            profanity_filter=True,
            vad_events=False,
        ),
    )
    tts = ManagedElevenLabsTTSService(
        api_key=settings.elevenlabs_api_key,
        voice_id=config.tts_voice_id,
        model=config.tts_model,
        params=ManagedElevenLabsTTSService.InputParams(language=config.target_language),
    )
    translator = IncrementalTranslationProcessor(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        system_prompt=build_translation_prompt(
            config.source_language_name,
            config.target_language_name,
        ),
        tts=tts,
    )

    vad_analyzer = SileroVADAnalyzer(
        params=VADParams(
            confidence=settings.vad_confidence,
            start_secs=settings.vad_start_secs,
            stop_secs=settings.vad_stop_secs,
            min_volume=settings.vad_min_volume,
        )
    )

    transport = SmallWebRTCTransport(
        webrtc_connection=webrtc_connection,
        params=TransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=vad_analyzer,
        ),
    )

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            translator,
            tts,
            transport.output(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("Client connected")

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Client disconnected")
        await task.cancel()

    runner = PipelineRunner(handle_sigint=False)

    await runner.run(task)
