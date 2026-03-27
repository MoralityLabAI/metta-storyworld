from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
LOCAL_METTA_BINS = [
    ROOT / ".venv" / "Scripts" / "metta.exe",
    ROOT / ".venv" / "Scripts" / "metta-py.exe",
]

WORLD_FILES = [
    "world/ontology.metta",
    "world/initial_state.metta",
    "world/scenarios/market_square.metta",
    "world/norms.metta",
    "world/affordances.metta",
    "rules/movement.metta",
    "rules/commerce.metta",
    "rules/social.metta",
    "rules/observation.metta",
    "rules/sanctions.metta",
    "agents/archetypes.metta",
    "agents/player.metta",
    "agents/guard.metta",
    "agents/merchant.metta",
    "engine/visibility.metta",
    "engine/scoring.metta",
    "engine/queries.metta",
    "engine/step.metta",
]


@dataclass
class MettaRunResult:
    ok: bool
    command: list[str]
    script: str
    stdout: str
    stderr: str
    returncode: int
    note: str


def build_load_script() -> str:
    parts: list[str] = []
    for rel_path in WORLD_FILES:
        full_path = ROOT / rel_path
        parts.append(f"; BEGIN {rel_path}")
        parts.append(full_path.read_text(encoding="utf-8").rstrip())
        parts.append(f"; END {rel_path}")
        parts.append("")
    return "\n".join(parts).rstrip()


def build_episode_script(actions: list[str]) -> str:
    lines = [build_load_script(), ""]
    for action in actions:
        lines.append(f"!(step-world {action.split()[1]} {action})")
    return "\n".join(lines) + "\n"


def run_script(script: str) -> MettaRunResult:
    metta_bin = None
    for candidate in LOCAL_METTA_BINS:
        if candidate.exists():
            metta_bin = str(candidate)
            break
    if not metta_bin:
        metta_bin = shutil.which("metta") or shutil.which("metta-py")
    if not metta_bin:
        return MettaRunResult(
            ok=False,
            command=[],
            script=script,
            stdout="",
            stderr="",
            returncode=-1,
            note="`metta` or `metta-py` CLI not found on PATH. Replay script exported for manual execution.",
        )

    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".metta",
        dir=ROOT,
        encoding="utf-8",
        delete=False,
    ) as handle:
        handle.write(script)
        script_path = Path(handle.name)

    try:
        proc = subprocess.run(
            [metta_bin, str(script_path)],
            text=True,
            capture_output=True,
            cwd=ROOT,
            check=False,
        )
    finally:
        script_path.unlink(missing_ok=True)

    return MettaRunResult(
        ok=proc.returncode == 0,
        command=[metta_bin, str(script_path)],
        script=script,
        stdout=proc.stdout,
        stderr=proc.stderr,
        returncode=proc.returncode,
        note="TODO: some MeTTa helper forms remain runtime-sensitive and may need normalization on other Hyperon builds.",
    )
