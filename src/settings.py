from dataclasses import dataclass
from functools import lru_cache
import os

from dotenv import load_dotenv


load_dotenv(override=True)


@dataclass(frozen=True)
class Settings:
    app_title: str = os.getenv("APP_TITLE", "Translate")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "7860"))

    deepgram_api_key: str = os.getenv("DEEPGRAM_API_KEY", "")
    deepgram_stt_model: str = os.getenv("DEEPGRAM_STT_MODEL", "nova-3-general")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "")
    elevenlabs_tts_model: str = os.getenv("ELEVENLABS_TTS_MODEL", "eleven_turbo_v2_5")

    vad_confidence: float = float(os.getenv("VAD_CONFIDENCE", "0.7"))
    vad_start_secs: float = float(os.getenv("VAD_START_SECS", "0.2"))
    vad_stop_secs: float = float(os.getenv("VAD_STOP_SECS", "0.2"))
    vad_min_volume: float = float(os.getenv("VAD_MIN_VOLUME", "0.6"))

    elevenlabs_voice_en: str = os.getenv("ELEVENLABS_VOICE_EN", "V12Xei7RDWSEq1q5UpCd")
    elevenlabs_voice_fr: str = os.getenv("ELEVENLABS_VOICE_FR", "m5U7XCsc8v988k2RJAqN")
    elevenlabs_voice_de: str = os.getenv("ELEVENLABS_VOICE_DE", "OCDYul75SEKSUI3jtFCT")
    elevenlabs_voice_es: str = os.getenv("ELEVENLABS_VOICE_ES", "1ctzUhkgUOhdrYPLo67n")
    elevenlabs_voice_pt: str = os.getenv("ELEVENLABS_VOICE_PT", "e06XicPETIbfUaeHM9zH")
    elevenlabs_voice_ar: str = os.getenv("ELEVENLABS_VOICE_AR", "QsV9PCczMIklRM6xLPAS")

    @property
    def elevenlabs_voice_ids(self) -> dict[str, str]:
        return {
            "en": self.elevenlabs_voice_en,
            "fr": self.elevenlabs_voice_fr,
            "de": self.elevenlabs_voice_de,
            "es": self.elevenlabs_voice_es,
            "pt": self.elevenlabs_voice_pt,
            "ar": self.elevenlabs_voice_ar,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
