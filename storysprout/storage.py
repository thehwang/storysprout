from __future__ import annotations

import json
from typing import Any

from genblaze_core import KeyStrategy, ObjectStorageSink
from genblaze_s3 import S3StorageBackend


def make_storage_sink(bucket: str, *, key_id: str | None = None, app_key: str | None = None):
    backend = S3StorageBackend.for_backblaze(
        bucket,
        key_id=key_id,
        app_key=app_key,
        preflight=False,
    )
    return ObjectStorageSink(backend, key_strategy=KeyStrategy.HIERARCHICAL), backend


def upload_json(backend: S3StorageBackend, key: str, payload: dict[str, Any]) -> str:
    data = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    backend.put(key, data, content_type="application/json")
    return backend.get_url(key)
