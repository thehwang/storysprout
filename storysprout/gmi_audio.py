from __future__ import annotations

from typing import Any

from genblaze_gmicloud import GMICloudAudioProvider


class StorySproutAudioProvider(GMICloudAudioProvider):
    """GMI's MiniMax / Inworld TTS queue expects ``text``; Genblaze steps use ``prompt``."""

    def prepare_payload(
        self,
        step,
        *,
        base_params: dict[str, Any] | None = None,
        validate_inputs: bool = True,
    ) -> dict[str, Any]:
        payload = super().prepare_payload(
            step, base_params=base_params, validate_inputs=validate_inputs
        )
        if payload.get("text") is None and payload.get("prompt") is not None:
            payload["text"] = payload["prompt"]
            del payload["prompt"]
        return payload
