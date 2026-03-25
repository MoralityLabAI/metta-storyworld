from pathlib import Path
import json

TRACE_PATH = Path(__file__).resolve().parents[1] / "traces" / "episode.jsonl"

def append_trace(record: dict) -> None:
    TRACE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with TRACE_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
