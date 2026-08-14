from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


class TranscriptWriter:
    def __init__(self, call_sid: str, scenario_id: str) -> None:
        self.call_sid = call_sid
        self.scenario_id = scenario_id
        self.started_at = datetime.now(UTC)
        self.events: list[dict[str, str]] = []

    def add(self, speaker: str, text: str) -> None:
        cleaned = text.strip()
        if cleaned:
            self.events.append({"at": datetime.now(UTC).isoformat(), "speaker": speaker, "text": cleaned})

    def save(self) -> Path:
        output = Path("artifacts/transcripts") / f"{self.call_sid}.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(
                {
                    "call_sid": self.call_sid,
                    "scenario_id": self.scenario_id,
                    "started_at": self.started_at.isoformat(),
                    "events": self.events,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return output
