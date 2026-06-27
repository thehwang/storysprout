from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    gmi_api_key: str | None
    b2_key_id: str | None
    b2_app_key: str | None
    b2_bucket: str
    b2_region: str | None
    chat_model: str
    chat_model_fallbacks: tuple[str, ...]
    image_model: str
    tts_model: str
    image_seed: int

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            gmi_api_key=os.environ.get("GMI_API_KEY"),
            b2_key_id=os.environ.get("B2_KEY_ID"),
            b2_app_key=os.environ.get("B2_APP_KEY"),
            b2_bucket=os.environ.get("B2_BUCKET", "storysprout"),
            b2_region=os.environ.get("B2_REGION"),
            chat_model=os.environ.get("STORYSPROUT_CHAT_MODEL", "deepseek-ai/DeepSeek-V4-Flash"),
            chat_model_fallbacks=(
                "deepseek-ai/DeepSeek-V4-Flash",
                "deepseek-ai/DeepSeek-V3.2",
                "Qwen/Qwen3.6-Plus",
                "meta-llama/Llama-3.3-70B-Instruct",
            ),
            image_model=os.environ.get("STORYSPROUT_IMAGE_MODEL", "seedream-5.0-lite"),
            tts_model=os.environ.get("STORYSPROUT_TTS_MODEL", "minimax-tts-speech-2.6-turbo"),
            image_seed=int(os.environ.get("STORYSPROUT_IMAGE_SEED", "42")),
        )

    def has_gmi(self) -> bool:
        return bool(self.gmi_api_key)

    def has_b2(self) -> bool:
        return bool(self.b2_key_id and self.b2_app_key and self.b2_bucket)
