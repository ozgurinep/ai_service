from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

_lock = asyncio.Lock()

_FEEDBACK_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "feedback"


def _today_path() -> Path:
    _FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return _FEEDBACK_DIR / f"feedback_{day}.jsonl"


async def append_feedback(payload: Dict[str, Any]) -> str:
    feedback_id = str(uuid.uuid4())
    record = {
        "feedback_id": feedback_id,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }
    line = json.dumps(record, ensure_ascii=False) + "\n"
    async with _lock:
        path = _today_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(line)
    return feedback_id
