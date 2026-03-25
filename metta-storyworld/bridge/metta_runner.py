from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]

WORLD_FILES = [
    "world/ontology.metta",
    "world/initial_state.metta",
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

def build_load_script() -> str:
    return "\n".join(f'!(import! &self "{p}")' for p in WORLD_FILES)

def run_metta(extra: str = "") -> str:
    script = build_load_script() + "\n" + extra
    proc = subprocess.run(
        ["metta"],
        input=script,
        text=True,
        capture_output=True,
        cwd=ROOT,
        check=False,
    )
    return proc.stdout + "\n" + proc.stderr
