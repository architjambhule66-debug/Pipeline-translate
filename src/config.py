from dataclasses import asdict, dataclass

from pipecat.transcriptions.language import Language

from src.settings import settings

@dataclass(frozen=True)
class TranslationConfig:
    id: str
    label: str
    source_language: Language
    target_language: Language
    source_language_name: str
    target_language_name: str
    tts_voice_id: str
    tts_model: str = settings.elevenlabs_tts_model


def build_translation_prompt(source_language_name: str, target_language_name: str) -> str:
    prompt = f"""You are a real-time translation agent. Translate the user's speech from {source_language_name} to {target_language_name}. 
    Reply only with the translation in {target_language_name}. 
    Do not answer the user, do not explain, do not add commentary, and do not mention that you are translating. 
    Keep names, numbers, and intent accurate. 
    Your output will be converted to speech, so avoid special formatting."""
    return prompt 


VOICE_IDS = settings.elevenlabs_voice_ids


TRANSLATION_CONFIGS = {
    "en-fr": TranslationConfig(
        id="en-fr",
        label="English to French",
        source_language=Language.EN,
        target_language=Language.FR,
        source_language_name="English",
        target_language_name="French",
        tts_voice_id=VOICE_IDS["fr"],
    ),
    "fr-en": TranslationConfig(
        id="fr-en",
        label="French to English",
        source_language=Language.FR,
        target_language=Language.EN,
        source_language_name="French",
        target_language_name="English",
        tts_voice_id=VOICE_IDS["en"],
    ),
    "en-de": TranslationConfig(
        id="en-de",
        label="English to German",
        source_language=Language.EN,
        target_language=Language.DE,
        source_language_name="English",
        target_language_name="German",
        tts_voice_id=VOICE_IDS["de"],
    ),
    "de-en": TranslationConfig(
        id="de-en",
        label="German to English",
        source_language=Language.DE,
        target_language=Language.EN,
        source_language_name="German",
        target_language_name="English",
        tts_voice_id=VOICE_IDS["en"],
    ),
    "en-es": TranslationConfig(
        id="en-es",
        label="English to Spanish",
        source_language=Language.EN,
        target_language=Language.ES,
        source_language_name="English",
        target_language_name="Spanish",
        tts_voice_id=VOICE_IDS["es"],
    ),
    "es-en": TranslationConfig(
        id="es-en",
        label="Spanish to English",
        source_language=Language.ES,
        target_language=Language.EN,
        source_language_name="Spanish",
        target_language_name="English",
        tts_voice_id=VOICE_IDS["en"],
    ),
    "en-pt": TranslationConfig(
        id="en-pt",
        label="English to Portuguese",
        source_language=Language.EN,
        target_language=Language.PT,
        source_language_name="English",
        target_language_name="Portuguese",
        tts_voice_id=VOICE_IDS["pt"],
    ),
    "pt-en": TranslationConfig(
        id="pt-en",
        label="Portuguese to English",
        source_language=Language.PT,
        target_language=Language.EN,
        source_language_name="Portuguese",
        target_language_name="English",
        tts_voice_id=VOICE_IDS["en"],
    ),
    "en-ar": TranslationConfig(
        id="en-ar",
        label="English to Arabic",
        source_language=Language.EN,
        target_language=Language.AR,
        source_language_name="English",
        target_language_name="Arabic",
        tts_voice_id=VOICE_IDS["ar"],
    ),
    "ar-en": TranslationConfig(
        id="ar-en",
        label="Arabic to English",
        source_language=Language.AR,
        target_language=Language.EN,
        source_language_name="Arabic",
        target_language_name="English",
        tts_voice_id=VOICE_IDS["en"],
    ),
}


def get_translation_config(config_id: str) -> TranslationConfig:
    if config_id not in TRANSLATION_CONFIGS:
        supported_ids = ", ".join(sorted(TRANSLATION_CONFIGS))
        raise ValueError(f"Unsupported translation config '{config_id}'. Supported values: {supported_ids}")
    return TRANSLATION_CONFIGS[config_id]


def list_translation_configs() -> list[dict[str, str]]:
    configs = []
    for config in TRANSLATION_CONFIGS.values():
        item = asdict(config)
        item["source_language"] = config.source_language.value
        item["target_language"] = config.target_language.value
        configs.append(item)
    return configs
