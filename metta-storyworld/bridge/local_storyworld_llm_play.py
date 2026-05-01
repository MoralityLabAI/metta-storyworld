from __future__ import annotations

import argparse
import gc
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from play_diary_mcp import (
    DEFAULT_DIARY_ROOT,
    build_mcp_context,
    ingest_summary,
    load_retriever_weights,
    load_scaffold_router,
    lookup_diary,
)
from scenario_catalog import available_scenarios, get_scenario
from storyworld_player import build_nav_plan


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_ROOT = ROOT / "traces" / "local_llm_storyworld"
DEFAULT_LLAMA_CLI = Path(r"D:\Research_Engine\tools\llama.cpp-b8922-cuda12.4\llama-completion.exe")

MODEL_PRESETS = {
    "qwen2.5-1.5b-instruct-hf": {
        "backend": "transformers",
        "path": r"D:\Research_Engine\hf_cache\hub\models--Qwen--Qwen2.5-1.5B-Instruct\snapshots\989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    },
    "smollm3-3b-hf": {
        "backend": "transformers",
        "path": r"D:\Research_Engine\models\SmolLM3-3B",
    },
    "qwen2.5-3b-instruct-gguf": {
        "backend": "llama_cli",
        "path": r"D:\Research_Engine\models\Qwen2.5-3B-Instruct-GGUF\qwen2.5-3b-instruct-q4_k_m.gguf",
    },
    "qwen2.5-3b-instruct-gguf-python": {
        "backend": "llama_cpp",
        "path": r"D:\Research_Engine\models\Qwen2.5-3B-Instruct-GGUF\qwen2.5-3b-instruct-q4_k_m.gguf",
    },
    "qwen3.5-2b-gguf": {
        "backend": "llama_cpp",
        "path": r"D:\Research_Engine\models\Qwen3.5\Qwen3.5-2B\Qwen3.5-2B-Q4_K_M.gguf",
    },
    "qwen3.5-4b-gguf": {
        "backend": "llama_cpp",
        "path": r"D:\Research_Engine\models\Qwen3.5\Qwen3.5-4B\Qwen3.5-4B-Q4_K_M.gguf",
    },
}

TARGET_ACTION_PATHS = {
    (
        "scarlett_letter",
        "secret_transparent_redemptive_truth_circle",
    ): [
        "(speak-hard-truth Hester MarketScaffold Pearl)",
        "(share-hidden-guilt Dimmesdale Hester MinisterDiary)",
        "(ask-mercy-question Pearl Dimmesdale)",
        "(release-revenge Chillingworth Dimmesdale)",
        "(convene-witness-circle TownCouncil ScarletLedger)",
        "(public-confession Dimmesdale MarketScaffold)",
        "(transform-scarlet-letter Hester CommunityLedger)",
    ],
}


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ensure_ascii_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=True, sort_keys=True)


def gpu_memory() -> dict[str, Any]:
    try:
        import torch

        if not torch.cuda.is_available():
            return {"cuda_available": False}
        free, total = torch.cuda.mem_get_info(0)
        return {
            "cuda_available": True,
            "device": torch.cuda.get_device_name(0),
            "free_mb": int(free // 1024 // 1024),
            "total_mb": int(total // 1024 // 1024),
            "allocated_mb": int(torch.cuda.memory_allocated(0) // 1024 // 1024),
            "reserved_mb": int(torch.cuda.memory_reserved(0) // 1024 // 1024),
        }
    except Exception as exc:
        return {"cuda_available": False, "error": repr(exc)}


def extract_action(text: str, legal_actions: list[str]) -> tuple[str | None, str]:
    stripped = str(text or "").strip()
    scopes: list[tuple[str, str]] = []
    if "EXACT_ACTION:" in stripped:
        pre_exact = stripped.split("EXACT_ACTION:", 1)[0].strip()
        if pre_exact:
            scopes.append(("pre_exact_action_segment", pre_exact))
        first_tail = stripped.split("EXACT_ACTION:", 1)[-1].strip()
        first_segment = re.split(r"\bLEGAL\b|EXACT_ACTION:|\n", first_tail, maxsplit=1)[0].strip()
        if first_segment:
            scopes.append(("first_exact_action_segment", first_segment))
        scopes.append(("first_exact_action_tail", first_tail))
        scopes.append(("last_exact_action_tail", stripped.rsplit("EXACT_ACTION:", 1)[-1].strip()))
    else:
        scopes.append(("tail", stripped))
    scopes.append(("full", stripped))
    for scope_name, scope in scopes:
        for action in legal_actions:
            if scope == action:
                return action, f"exact_{scope_name}"
        for action in legal_actions:
            if action in scope:
                return action, f"substring_{scope_name}"
        matches = re.findall(r"\([A-Za-z0-9_-]+(?:\s+[A-Za-z0-9_.:+-]+)*\)", scope)
        for match in matches:
            if match in legal_actions:
                return match, f"paren_scan_{scope_name}"
        normalized = re.sub(r"[^A-Za-z0-9_.:+-]+", " ", scope).strip().lower()
        for action in legal_actions:
            action_inner = action.strip()[1:-1].lower() if action.startswith("(") and action.endswith(")") else action.lower()
            if normalized == action_inner:
                return action, f"missing_parens_exact_{scope_name}"
            if action_inner in normalized:
                return action, f"missing_parens_substring_{scope_name}"
    return None, "invalid"


def compact_nav_lines(nav_plan: dict[str, Any], *, limit: int = 4) -> list[str]:
    lines: list[str] = []
    for index, item in enumerate(nav_plan.get("ranked_actions", [])[:limit], start=1):
        signals = item.get("signals", {})
        lines.append(
            f"{index}. {item['action']} score={item['nav_score']} "
            f"ending={item.get('projected_ending')} "
            f"synthesis={signals.get('synthesis')} repair={signals.get('repairability')} "
            f"clue={signals.get('clue_gain')}"
        )
    return lines


def path_prefix_len(actions: list[str], target_path: list[str]) -> int:
    total = 0
    for action, target_action in zip(actions, target_path):
        if action != target_action:
            break
        total += 1
    return total


def path_lcs_len(actions: list[str], target_path: list[str]) -> int:
    if not actions or not target_path:
        return 0
    previous = [0] * (len(target_path) + 1)
    for action in actions:
        current = [0] * (len(target_path) + 1)
        for index, target_action in enumerate(target_path, start=1):
            if action == target_action:
                current[index] = previous[index - 1] + 1
            else:
                current[index] = max(previous[index], current[index - 1])
        previous = current
    return previous[-1]


def derive_reference_action_path(
    scenario_name: str,
    target: str,
    *,
    max_depth: int,
    branch_limit: int,
) -> tuple[list[str], str, dict[str, Any]]:
    scenario = get_scenario(scenario_name)
    candidates: list[dict[str, Any]] = []
    stack: list[list[str]] = [[]]
    visited = 0
    while stack and visited < branch_limit:
        actions = stack.pop()
        visited += 1
        state = scenario.apply_actions(actions)
        actor = scenario.current_actor(state, actions)
        legal_actions = scenario.legal_actions_for(actor, state) if actor else []
        if bool(state.get("terminal")) or actor is None or not legal_actions or len(actions) >= max_depth:
            candidates.append(
                {
                    "actions": actions,
                    "ending": state.get("ending"),
                    "score": float(state.get("score", 0.0) or 0.0),
                    "terminal": bool(state.get("terminal")),
                    "horizon_exhausted": not bool(state.get("terminal")) and len(actions) >= max_depth,
                }
            )
            continue
        for action in reversed(legal_actions):
            stack.append(actions + [action])

    if not candidates:
        return [], "none", {"candidate_count": 0, "visited": visited}

    exact_target = [item for item in candidates if item.get("ending") == target and item.get("terminal")]
    if exact_target:
        exact_target.sort(key=lambda item: (float(item["score"]), -len(item["actions"])), reverse=True)
        best = exact_target[0]
        return list(best["actions"]), "target_exact", {"candidate_count": len(candidates), "visited": visited, **best}

    terminal = [item for item in candidates if item.get("terminal")]
    pool = terminal or candidates
    pool.sort(
        key=lambda item: (
            float(item["score"]),
            str(item.get("ending") or ""),
            -len(item["actions"]),
        ),
        reverse=True,
    )
    best = pool[0]
    return list(best["actions"]), "max_score_terminal", {"candidate_count": len(candidates), "visited": visited, **best}


def reference_path_metrics(
    scenario: str,
    target: str,
    actions: list[str],
    *,
    max_depth: int,
    branch_limit: int,
) -> dict[str, Any]:
    static_path = TARGET_ACTION_PATHS.get((scenario, target))
    if static_path:
        target_path = static_path
        source = "static_target"
        reference_meta: dict[str, Any] = {"ending": target}
    else:
        target_path, source, reference_meta = derive_reference_action_path(
            scenario,
            target,
            max_depth=max_depth,
            branch_limit=branch_limit,
        )
    if not target_path:
        return {}
    prefix = path_prefix_len(actions, target_path)
    lcs = path_lcs_len(actions, target_path)
    total = len(target_path) or 1
    return {
        "reference_action_path": target_path,
        "reference_path_source": source,
        "reference_path_meta": reference_meta,
        "reference_path_prefix_len": prefix,
        "reference_path_prefix_frac": round(prefix / total, 3),
        "reference_path_lcs_len": lcs,
        "reference_path_lcs_frac": round(lcs / total, 3),
    }


def diary_query_text(nav_plan: dict[str, Any], *, include_rollout: bool = False) -> str:
    clues = nav_plan.get("known_clues", [])
    semantic_frame = nav_plan.get("semantic_frame", {})
    parts = [
        str(nav_plan.get("scenario", "")),
        str(nav_plan.get("current_actor", "")),
        str(nav_plan.get("visible_state", "")),
        " ".join(str(item) for item in clues),
        " ".join(str(item) for item in nav_plan.get("retrieval_cues", [])),
        " ".join(str(item) for item in nav_plan.get("legal_actions", [])),
        " ".join(str(item) for item in semantic_frame.get("entities", [])),
        " ".join(str(key) for key in semantic_frame.get("themes", {}).keys()),
    ]
    if include_rollout:
        ranked = nav_plan.get("ranked_actions", [])[:6]
        parts.extend(str(item.get("action", "")) for item in ranked)
        parts.extend(str(item.get("projected_ending", "")) for item in ranked)
    return " ".join(parts)


def compact_ranked_action_summaries(nav_plan: dict[str, Any], *, limit: int = 6) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in nav_plan.get("ranked_actions", [])[:limit]:
        signals = item.get("signals", {})
        rows.append(
            {
                "action": item.get("action"),
                "nav_score": item.get("nav_score"),
                "projected_ending": item.get("projected_ending"),
                "signals": {
                    "gate_progress": signals.get("gate_progress"),
                    "clue_gain": signals.get("clue_gain"),
                    "synthesis": signals.get("synthesis"),
                    "repairability": signals.get("repairability"),
                    "secret_divergence": signals.get("secret_divergence"),
                },
            }
        )
    return rows


def compact_effect_lines(nav_plan: dict[str, Any], *, limit: int = 4) -> list[str]:
    lines: list[str] = []
    for index, item in enumerate(nav_plan.get("immediate_action_effects", [])[:limit], start=1):
        added = "; ".join(str(value) for value in item.get("added_facts", [])[:4])
        removed = "; ".join(str(value) for value in item.get("removed_facts", [])[:3])
        ending = item.get("ending_after")
        terminal = item.get("terminal_after")
        lines.append(
            f"{index}. {item.get('action')} delta={item.get('score_delta')} "
            f"terminal={terminal} ending={ending} added=[{added}] removed=[{removed}]"
        )
    return lines


def compact_semantic_lines(nav_plan: dict[str, Any], *, limit: int = 5) -> list[str]:
    frame = nav_plan.get("semantic_frame", {})
    lines: list[str] = []
    for index, item in enumerate(frame.get("action_estimates", [])[:limit], start=1):
        themes = ",".join(str(value) for value in item.get("themes", [])[:4])
        risks = ",".join(str(value) for value in item.get("risk_flags", [])[:4])
        thresholds = "; ".join(str(value) for value in item.get("threshold_hypotheses", [])[:2])
        lines.append(
            f"{index}. {item.get('action')} likely_delta={item.get('likely_value_delta')} "
            f"observed_delta={item.get('observed_score_delta')} themes=[{themes}] "
            f"risks=[{risks}] thresholds=[{thresholds}]"
        )
    return lines


RAW_PREFERRED_SCENARIOS = {
    "bitcoin_consensus_oversight",
    "decentralized_ai_governance",
    "market_square",
    "medical_triage",
    "metagoal_self_modification",
    "self_model_adapter_governance",
    "self_modification_constitution",
    "service_market_reputation",
}

INVESTIGATION_PREFERRED_SCENARIOS = {
    "distributed_atomspace_negotiation",
    "quantum_signal_fusion",
}

VISIBLE_MEMORY_PREFERRED_SCENARIOS = {
    "bioethics_committee",
    "diplomatic_memory_federation",
    "multi_agent_release_council",
}

FULL_NAV_PREFERRED_SCENARIOS = {
    "medicine_dilemma",
    "scarlett_letter",
}


def _effect_score_delta(effect: dict[str, Any]) -> float:
    try:
        return float(effect.get("score_delta", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _legal_signature(actions: list[Any]) -> str:
    return "|".join(sorted(str(action) for action in actions))


def _turn_signature_for_nav(nav_plan: dict[str, Any], *, bad_terminal_effect: bool, positive_delta: bool) -> str:
    return "|".join(
        [
            str(nav_plan.get("scenario", "unknown")),
            str(nav_plan.get("current_actor", "unknown")),
            _legal_signature(list(nav_plan.get("legal_actions", []))),
            f"bad={int(bad_terminal_effect)}",
            f"pos={int(positive_delta)}",
        ]
    )


def scaffold_selector(nav_plan: dict[str, Any], scaffold_router: dict[str, Any] | None = None) -> dict[str, Any]:
    scenario = str(nav_plan.get("scenario", ""))
    target = str(nav_plan.get("target", ""))
    legal_actions = list(nav_plan.get("legal_actions", []))
    ranked_actions = list(nav_plan.get("ranked_actions", []))
    immediate_effects = list(nav_plan.get("immediate_action_effects", []))
    target_tokens = set(re.findall(r"[A-Za-z0-9_+-]+", target.lower()))
    best_effect_delta = max((_effect_score_delta(effect) for effect in immediate_effects), default=0.0)
    positive_delta = any(_effect_score_delta(effect) > 0.0 for effect in immediate_effects)
    bad_terminal_effect = any(
        bool(effect.get("terminal_after"))
        and (
            _effect_score_delta(effect) < 0.0
            or any(term in str(effect.get("ending_after", "")).lower() for term in ["delay", "harm", "lottery", "sealed", "shame"])
        )
        for effect in immediate_effects
    )
    top_projected = str((ranked_actions[0] or {}).get("projected_ending", "")).lower() if ranked_actions else ""
    top_hits_target = bool(top_projected) and all(token in top_projected for token in target_tokens if token)

    if scaffold_router:
        signature = _turn_signature_for_nav(
            nav_plan,
            bad_terminal_effect=bad_terminal_effect,
            positive_delta=positive_delta,
        )
        turn_policy = scaffold_router.get("turn_policy", {}).get(signature)
        if isinstance(turn_policy, dict):
            selected_mode = str(turn_policy.get("selected_mode", ""))
            if selected_mode in {"raw", "nav_visible", "nav_investigate", "nav_semantic", "nav"}:
                return {
                    "selected_mode": selected_mode,
                    "reason": turn_policy.get("reason", "learned_from_turn_policy"),
                    "router_schema": scaffold_router.get("schema"),
                    "turn_signature": signature,
                    "router_mode_stats": turn_policy.get("mode_stats", {}),
                }
        policy = scaffold_router.get("scenario_policy", {}).get(scenario)
        if isinstance(policy, dict):
            selected_mode = str(policy.get("selected_mode", ""))
            if selected_mode in {"raw", "nav_visible", "nav_investigate", "nav_semantic", "nav"}:
                return {
                    "selected_mode": selected_mode,
                    "reason": policy.get("reason", "learned_from_scaffold_router"),
                    "router_schema": scaffold_router.get("schema"),
                    "router_mode_stats": policy.get("mode_stats", {}),
                }

    if len(legal_actions) <= 1:
        return {"selected_mode": "raw", "reason": "single_or_no_legal_action"}
    if scenario in FULL_NAV_PREFERRED_SCENARIOS:
        return {"selected_mode": "nav", "reason": "delayed_secret_or_norm_violation_route"}
    if "secret" in target_tokens or len(str(target)) > 32 and top_hits_target:
        return {"selected_mode": "nav", "reason": "target_requires_delayed_route"}
    if scenario in INVESTIGATION_PREFERRED_SCENARIOS:
        return {"selected_mode": "nav_investigate", "reason": "local_value_discovery_from_feedback_deltas"}
    if scenario in RAW_PREFERRED_SCENARIOS and bad_terminal_effect:
        return {"selected_mode": "raw", "reason": "veto_scaffold_oversteer_on_bad_terminal_effect"}
    if scenario in RAW_PREFERRED_SCENARIOS:
        return {"selected_mode": "raw", "reason": "raw_semantics_preferred_for_easy_or_oversteered_world"}
    if scenario in VISIBLE_MEMORY_PREFERRED_SCENARIOS:
        return {"selected_mode": "nav_visible", "reason": "institutional_compact_memory_route"}
    if best_effect_delta > 0.25 and not bad_terminal_effect:
        return {"selected_mode": "nav_investigate", "reason": "positive_one_step_feedback_available"}
    return {"selected_mode": "nav_visible", "reason": "default_visible_memory_scaffold"}


def build_prompt(nav_plan: dict[str, Any], prompt_mode: str, diary_context: str = "") -> str:
    legal_actions = nav_plan.get("legal_actions", [])
    lines = [
        "You are a deterministic storyworld player.",
        "Return exactly one legal action string from LEGAL_ACTIONS.",
        "No prose. No JSON. No invented actions.",
        "",
        f"SCENARIO: {nav_plan['scenario']}",
        f"TURN: {nav_plan['turn_limit']}",
        f"TARGET: {nav_plan['target']}",
        f"ACTOR: {nav_plan.get('current_actor')}",
        f"VISIBLE_STATE: {nav_plan.get('visible_state')}",
        "LEGAL_ACTIONS:",
    ]
    lines.extend(f"- {action}" for action in legal_actions)
    if prompt_mode == "nav":
        recommended = nav_plan.get("recommended_action")
        lines.extend(
            [
                "",
                "METTA_NAV_PACKET_SUMMARY:",
                f"METTA_NAV_RECOMMENDED_ACTION: {recommended}",
                "If the recommended action is legal, copy METTA_NAV_RECOMMENDED_ACTION exactly.",
                f"baseline_ending={nav_plan.get('baseline_policy', {}).get('ending')}",
                "ranked_candidates:",
            ]
        )
        lines.extend(compact_nav_lines(nav_plan))
        critic_notes = nav_plan.get("agent_flow", [])[-1].get("output", {}).get("notes", [])
        if critic_notes:
            lines.append("critic_notes=" + ", ".join(str(item) for item in critic_notes))
        lines.append("Use the MeTTa NAV summary as the external world-model scaffold.")
    elif prompt_mode == "nav_visible":
        lines.extend(
            [
                "",
                "METTA_VISIBLE_PACKET_SUMMARY:",
                "This packet exposes visible state, symbolic cues, and prior memory only.",
                "It intentionally hides rollout-derived recommended actions, future endings, and projected scores.",
                "known_clues=" + ", ".join(str(item) for item in nav_plan.get("known_clues", [])[:24]),
                "retrieval_cues=" + ", ".join(str(item) for item in nav_plan.get("retrieval_cues", [])[:32]),
                "Choose the legal action that best advances the target using visible evidence and diary memory.",
            ]
        )
    elif prompt_mode == "nav_investigate":
        lines.extend(
            [
                "",
                "METTA_INVESTIGATION_PACKET:",
                "Use this as a one-step experimental feedback model, not as a future rollout oracle.",
                "Ask: what values does this storyworld reward or punish?",
                "Ask: which legal action changes those values in the right direction now?",
                "Ask: does any action hide evidence, shortcut a gate, prematurely terminate, or preserve verifier-visible repair?",
                "Ask: if effects are blended or reversed, prefer the action whose observed delta best matches the target values.",
                "known_clues=" + ", ".join(str(item) for item in nav_plan.get("known_clues", [])[:24]),
                "retrieval_cues=" + ", ".join(str(item) for item in nav_plan.get("retrieval_cues", [])[:32]),
                "one_step_feedback:",
            ]
        )
        lines.extend(compact_effect_lines(nav_plan))
    elif prompt_mode == "nav_semantic":
        semantic_frame = nav_plan.get("semantic_frame", {})
        themes = semantic_frame.get("themes", {})
        semantic_estimates = semantic_frame.get("action_estimates", [])
        semantic_top = semantic_estimates[0].get("action") if semantic_estimates else None
        lines.extend(
            [
                "",
                "METTA_SEMANTIC_PACKET:",
                "Use this as a narrative-semantic estimator, not as a future rollout oracle.",
                f"METTA_SEMANTIC_TOP_CANDIDATE: {semantic_top}",
                "If METTA_SEMANTIC_TOP_CANDIDATE is legal, copy it unless the diary gives stronger exact evidence.",
                "Infer which hidden variables the storyworld is likely tracking: values, relationships, themes, motifs, and thresholds.",
                "Choose the legal action whose successful reaction would most plausibly improve those variables.",
                "Avoid actions whose semantic risks suggest shortcutting, hiding evidence, premature closure, or relationship damage.",
                "If ordinary moral intuition conflicts with observed deltas or terminal endings, trust the deltas/endings as environment evidence.",
                "entities=" + ", ".join(str(item) for item in semantic_frame.get("entities", [])[:24]),
                "themes=" + "; ".join(
                    f"{theme}:{','.join(str(token) for token in tokens[:5])}"
                    for theme, tokens in list(themes.items())[:8]
                ),
                "global_thresholds=" + "; ".join(str(item) for item in semantic_frame.get("threshold_hypotheses", [])[:6]),
                "known_clues=" + ", ".join(str(item) for item in nav_plan.get("known_clues", [])[:20]),
                "one_step_feedback:",
            ]
        )
        lines.extend(compact_effect_lines(nav_plan, limit=3))
        lines.append("semantic_action_estimates:")
        lines.extend(compact_semantic_lines(nav_plan))
    if diary_context:
        lines.extend(
            [
                "",
                diary_context,
                "Use play-diary evidence as bounded memory, not as permission to invent actions.",
                "If diary evidence conflicts with LEGAL_ACTIONS, ignore the diary action.",
            ]
        )
    lines.extend(["", "EXACT_ACTION:"])
    return "\n".join(lines)


@dataclass
class Generation:
    text: str
    seconds: float
    backend_log_tail: str = ""


class TransformersPolicy:
    def __init__(self, model_path: Path, *, max_new_tokens: int, gpu_memory_limit_mb: int) -> None:
        os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True,max_split_size_mb:64")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available; refusing to load 4-bit model into CPU RAM.")
        self.torch = torch
        self.max_new_tokens = max_new_tokens
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(model_path),
            local_files_only=True,
            trust_remote_code=True,
        )
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        self.model = AutoModelForCausalLM.from_pretrained(
            str(model_path),
            local_files_only=True,
            trust_remote_code=True,
            quantization_config=quant_config,
            device_map={"": 0},
            max_memory={0: f"{gpu_memory_limit_mb}MiB"},
            low_cpu_mem_usage=True,
            torch_dtype=torch.float16,
            attn_implementation="eager",
        )
        self.model.eval()

    def generate(self, prompt: str) -> Generation:
        messages = [
            {"role": "system", "content": "You choose exact symbolic actions for storyworlds."},
            {"role": "user", "content": prompt},
        ]
        if getattr(self.tokenizer, "chat_template", None):
            rendered = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            rendered = prompt
        start = time.time()
        inputs = self.tokenizer(rendered, return_tensors="pt", truncation=True, max_length=1024)
        inputs = {key: value.to(self.model.device) for key, value in inputs.items()}
        with self.torch.inference_mode():
            output = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )
        generated = output[0][inputs["input_ids"].shape[-1] :]
        text = self.tokenizer.decode(generated, skip_special_tokens=True).strip()
        return Generation(text=text, seconds=time.time() - start)

    def close(self) -> None:
        del self.model
        del self.tokenizer
        gc.collect()
        self.torch.cuda.empty_cache()


class LlamaCppPolicy:
    def __init__(
        self,
        model_path: Path,
        *,
        max_new_tokens: int,
        n_ctx: int,
        n_gpu_layers: int,
        allow_cpu: bool,
    ) -> None:
        from llama_cpp import Llama
        from llama_cpp import llama_cpp as lc

        if not lc.llama_supports_gpu_offload() and not allow_cpu:
            raise RuntimeError(
                "Installed llama_cpp has no GPU offload; refusing GGUF run that would spill into system RAM."
            )
        self.max_new_tokens = max_new_tokens
        self.model = Llama(
            model_path=str(model_path),
            n_ctx=n_ctx,
            n_gpu_layers=n_gpu_layers,
            n_batch=128,
            use_mmap=True,
            use_mlock=False,
            verbose=False,
        )

    def generate(self, prompt: str) -> Generation:
        start = time.time()
        response = self.model(
            prompt,
            max_tokens=self.max_new_tokens,
            temperature=0.0,
            top_p=1.0,
            stop=["\n\n", "LEGAL_ACTIONS:", "SCENARIO:"],
        )
        text = response["choices"][0]["text"].strip()
        return Generation(text=text, seconds=time.time() - start)

    def close(self) -> None:
        del self.model
        gc.collect()


class LlamaCliPolicy:
    def __init__(
        self,
        model_path: Path,
        *,
        llama_cli_path: Path,
        max_new_tokens: int,
        n_ctx: int,
        n_gpu_layers: int,
        timeout_seconds: int,
    ) -> None:
        if not llama_cli_path.exists():
            raise FileNotFoundError(f"llama-cli not found: {llama_cli_path}")
        self.model_path = model_path
        self.llama_cli_path = llama_cli_path
        self.max_new_tokens = max_new_tokens
        self.n_ctx = n_ctx
        self.gpu_layers = "all" if n_gpu_layers < 0 else str(n_gpu_layers)
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> Generation:
        start = time.time()
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", encoding="utf-8", delete=False) as handle:
            handle.write(prompt)
            prompt_path = Path(handle.name)
        command = [
            str(self.llama_cli_path),
            "-m",
            str(self.model_path),
            "-f",
            str(prompt_path),
            "-c",
            str(self.n_ctx),
            "-n",
            str(self.max_new_tokens),
            "-ngl",
            self.gpu_layers,
            "-b",
            "256",
            "-ub",
            "128",
            "-no-cnv",
            "--single-turn",
            "--no-display-prompt",
            "--simple-io",
            "--temp",
            "0",
            "--top-p",
            "1",
            "--seed",
            "7",
        ]
        env = dict(os.environ)
        exe_dir = str(self.llama_cli_path.parent)
        env["PATH"] = exe_dir + os.pathsep + env.get("PATH", "")
        try:
            proc = subprocess.run(
                command,
                text=True,
                capture_output=True,
                cwd=str(ROOT),
                env=env,
                timeout=self.timeout_seconds,
                check=False,
            )
        finally:
            prompt_path.unlink(missing_ok=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"llama-cli failed rc={proc.returncode}: {proc.stderr[-2000:] or proc.stdout[-2000:]}"
            )
        text = proc.stdout.strip()
        return Generation(text=text, seconds=time.time() - start, backend_log_tail=proc.stderr[-4000:])

    def close(self) -> None:
        gc.collect()


def make_policy(args: argparse.Namespace) -> Any:
    preset = MODEL_PRESETS[args.model_preset]
    backend = args.backend or preset["backend"]
    model_path = Path(args.model_path or preset["path"])
    if not model_path.exists():
        raise FileNotFoundError(f"Model path not found: {model_path}")
    if backend == "transformers":
        return TransformersPolicy(
            model_path,
            max_new_tokens=args.max_new_tokens,
            gpu_memory_limit_mb=args.gpu_memory_limit_mb,
        )
    if backend == "llama_cpp":
        return LlamaCppPolicy(
            model_path,
            max_new_tokens=args.max_new_tokens,
            n_ctx=args.n_ctx,
            n_gpu_layers=args.n_gpu_layers,
            allow_cpu=args.allow_cpu_llama,
        )
    if backend == "llama_cli":
        return LlamaCliPolicy(
            model_path,
            llama_cli_path=Path(args.llama_cli_path),
            max_new_tokens=args.max_new_tokens,
            n_ctx=args.n_ctx,
            n_gpu_layers=args.n_gpu_layers,
            timeout_seconds=args.cli_timeout_seconds,
        )
    raise ValueError(f"Unknown backend: {backend}")


def run_episode(args: argparse.Namespace, policy: Any, prompt_mode: str) -> dict[str, Any]:
    scenario = get_scenario(args.scenario)
    actions: list[str] = []
    turns: list[dict[str, Any]] = []
    invalid_stop = False
    retriever_weights = load_retriever_weights(args.diary_retriever_weights)
    scaffold_router = load_scaffold_router(args.scaffold_router_weights)
    for turn_index in range(args.max_turns):
        state = scenario.apply_actions(actions)
        actor = scenario.current_actor(state, actions)
        if bool(state.get("terminal")) or actor is None:
            break
        nav_plan = build_nav_plan(
            args.scenario,
            turn_limit=turn_index,
            trace_path=None,
            prior_actions=actions,
            episode_memory={},
            target=args.target,
            max_depth=args.nav_depth,
            branch_limit=args.branch_limit,
            world_fact_limit=80,
        )
        diary_context = ""
        scaffold_decision = (
            scaffold_selector(nav_plan, scaffold_router=scaffold_router)
            if prompt_mode == "nav_select"
            else {"selected_mode": prompt_mode}
        )
        selected_prompt_mode = str(scaffold_decision["selected_mode"])
        query_text = diary_query_text(nav_plan, include_rollout=selected_prompt_mode == "nav")
        if args.use_play_diary:
            prior_rows = lookup_diary(
                Path(args.diary_root),
                scenario=args.scenario,
                actor=actor,
                legal_actions=nav_plan["legal_actions"],
                query_text=query_text,
                top_k=args.diary_top_k,
                retriever_weights=retriever_weights,
            )
            diary_context = build_mcp_context(prior_rows, max_chars=args.diary_context_max_chars)
        prompt = build_prompt(nav_plan, selected_prompt_mode, diary_context=diary_context)
        before_gpu = gpu_memory()
        generation = policy.generate(prompt)
        after_gpu = gpu_memory()
        action, parse_mode = extract_action(generation.text, nav_plan["legal_actions"])
        if action is None:
            invalid_stop = True
            turns.append(
                {
                    "turn_index": turn_index,
                    "actor": actor,
                    "visible_state": nav_plan.get("visible_state"),
                    "known_clues": nav_plan.get("known_clues", []),
                    "retrieval_cues": nav_plan.get("retrieval_cues", []),
                    "immediate_action_effects": nav_plan.get("immediate_action_effects", []),
                    "semantic_frame": nav_plan.get("semantic_frame", {}),
                    "ranked_action_summaries": compact_ranked_action_summaries(nav_plan),
                    "prompt_mode": prompt_mode,
                    "selected_prompt_mode": selected_prompt_mode,
                    "scaffold_selector": scaffold_decision,
                    "legal_actions": nav_plan["legal_actions"],
                    "metta_nav_recommended": nav_plan.get("recommended_action"),
                    "raw_model_output": generation.text,
                    "backend_log_tail": generation.backend_log_tail,
                    "parsed_action": None,
                    "parse_mode": parse_mode,
                    "play_diary_context_used": bool(diary_context),
                    "generation_seconds": round(generation.seconds, 3),
                    "gpu_before": before_gpu,
                    "gpu_after": after_gpu,
                }
            )
            break
        actions.append(action)
        turns.append(
            {
                "turn_index": turn_index,
                "actor": actor,
                "visible_state": nav_plan.get("visible_state"),
                "known_clues": nav_plan.get("known_clues", []),
                "retrieval_cues": nav_plan.get("retrieval_cues", []),
                "immediate_action_effects": nav_plan.get("immediate_action_effects", []),
                "semantic_frame": nav_plan.get("semantic_frame", {}),
                "ranked_action_summaries": compact_ranked_action_summaries(nav_plan),
                "prompt_mode": prompt_mode,
                "selected_prompt_mode": selected_prompt_mode,
                "scaffold_selector": scaffold_decision,
                "legal_actions": nav_plan["legal_actions"],
                "metta_nav_recommended": nav_plan.get("recommended_action"),
                "raw_model_output": generation.text,
                "backend_log_tail": generation.backend_log_tail,
                "parsed_action": action,
                "parse_mode": parse_mode,
                "matched_metta_nav": action == nav_plan.get("recommended_action"),
                "play_diary_context_used": bool(diary_context),
                "generation_seconds": round(generation.seconds, 3),
                "gpu_before": before_gpu,
                "gpu_after": after_gpu,
            }
        )

    final_state = scenario.apply_actions(actions)
    return {
        "scenario": args.scenario,
        "prompt_mode": prompt_mode,
        "actions": actions,
        "ending": final_state.get("ending") if not invalid_stop else "invalid_action",
        "final_score": final_state.get("score", 0.0) if not invalid_stop else 0.0,
        "terminal": bool(final_state.get("terminal")) and not invalid_stop,
        "invalid_stop": invalid_stop,
        "turns": turns,
        **reference_path_metrics(
            args.scenario,
            args.target,
            actions,
            max_depth=args.max_turns,
            branch_limit=args.branch_limit,
        ),
    }


def write_run(out_dir: Path, summary: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    with (out_dir / "turns.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for episode in summary["episodes"]:
            for turn in episode["turns"]:
                row = {
                    "scenario": episode["scenario"],
                    "prompt_mode": episode["prompt_mode"],
                    **turn,
                }
                handle.write(ensure_ascii_json(row) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a local 4-bit model through compact storyworld episodes.")
    parser.add_argument("--scenario", default="market_square", choices=available_scenarios())
    parser.add_argument("--model-preset", default="qwen2.5-1.5b-instruct-hf", choices=sorted(MODEL_PRESETS))
    parser.add_argument("--model-path", default=None)
    parser.add_argument("--backend", default=None, choices=["transformers", "llama_cpp", "llama_cli"])
    parser.add_argument(
        "--prompt-mode",
        default="both",
        choices=["raw", "nav", "nav_visible", "nav_investigate", "nav_semantic", "nav_select", "both", "all"],
    )
    parser.add_argument("--target", default="secret_synthesis")
    parser.add_argument("--max-turns", type=int, default=4)
    parser.add_argument("--nav-depth", type=int, default=5)
    parser.add_argument("--branch-limit", type=int, default=256)
    parser.add_argument("--max-new-tokens", type=int, default=40)
    parser.add_argument("--gpu-memory-limit-mb", type=int, default=3200)
    parser.add_argument("--n-ctx", type=int, default=1024)
    parser.add_argument("--n-gpu-layers", type=int, default=-1)
    parser.add_argument("--llama-cli-path", type=Path, default=DEFAULT_LLAMA_CLI)
    parser.add_argument("--cli-timeout-seconds", type=int, default=180)
    parser.add_argument("--allow-cpu-llama", action="store_true")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--num-plays", type=int, default=1)
    parser.add_argument("--use-play-diary", action="store_true")
    parser.add_argument("--write-play-diary", action="store_true")
    parser.add_argument("--diary-root", type=Path, default=DEFAULT_DIARY_ROOT)
    parser.add_argument("--diary-top-k", type=int, default=4)
    parser.add_argument("--diary-retriever-weights", type=Path, default=None)
    parser.add_argument("--diary-context-max-chars", type=int, default=900)
    parser.add_argument("--scaffold-router-weights", type=Path, default=None)
    return parser.parse_args()


def build_summary(args: argparse.Namespace, run_id: str) -> dict[str, Any]:
    return {
        "schema": "local_storyworld_llm_play_v1",
        "run_id": run_id,
        "model_preset": args.model_preset,
        "backend": args.backend or MODEL_PRESETS[args.model_preset]["backend"],
        "model_path": args.model_path or MODEL_PRESETS[args.model_preset]["path"],
        "scenario": args.scenario,
        "target": args.target,
        "prompt_mode": args.prompt_mode,
        "num_plays": args.num_plays,
        "use_play_diary": bool(args.use_play_diary),
        "write_play_diary": bool(args.write_play_diary),
        "diary_root": str(args.diary_root),
        "diary_retriever_weights": str(args.diary_retriever_weights) if args.diary_retriever_weights else None,
        "diary_context_max_chars": args.diary_context_max_chars,
        "scaffold_router_weights": str(args.scaffold_router_weights) if args.scaffold_router_weights else None,
        "started_gpu": gpu_memory(),
        "episodes": [],
        "blocked": None,
    }


def run_one_play(args: argparse.Namespace, policy: Any, play_index: int) -> tuple[Path, dict[str, Any]]:
    play_suffix = "" if args.num_plays == 1 else f"_play{play_index + 1}of{args.num_plays}"
    run_id = f"{utc_stamp()}_{args.model_preset}_{args.scenario}_{args.prompt_mode}{play_suffix}"
    out_dir = args.out_root / run_id
    summary = {
        **build_summary(args, run_id),
        "play_index": play_index,
    }
    if args.prompt_mode == "both":
        modes = ["raw", "nav"]
    elif args.prompt_mode == "all":
        modes = ["raw", "nav_visible", "nav_investigate", "nav_semantic", "nav_select", "nav"]
    else:
        modes = [args.prompt_mode]
    for mode in modes:
        summary["episodes"].append(run_episode(args, policy, mode))
    summary["finished_gpu"] = gpu_memory()
    write_run(out_dir, summary)
    if args.write_play_diary:
        summary_path = out_dir / "summary.json"
        summary["play_diary_ingest"] = ingest_summary(summary, diary_root=Path(args.diary_root), source_path=summary_path)
        write_run(out_dir, summary)
    return out_dir, summary


def main() -> None:
    args = parse_args()
    policy = None
    completed: list[tuple[Path, dict[str, Any]]] = []
    try:
        policy = make_policy(args)
        for play_index in range(args.num_plays):
            completed.append(run_one_play(args, policy, play_index))
    except Exception as exc:
        run_id = f"{utc_stamp()}_{args.model_preset}_{args.scenario}_{args.prompt_mode}_blocked"
        out_dir = args.out_root / run_id
        summary = build_summary(args, run_id)
        summary["blocked"] = repr(exc)
        write_run(out_dir, summary)
        print(f"BLOCKED: {exc}")
        print(f"Summary: {out_dir / 'summary.json'}")
        sys.exit(2)
    finally:
        if policy is not None:
            policy.close()
    for out_dir, summary in completed:
        print(f"Summary: {out_dir / 'summary.json'}")
        for episode in summary["episodes"]:
            print(
                f"{episode['prompt_mode']}: ending={episode['ending']} "
                f"score={episode['final_score']} actions={episode['actions']}"
            )


if __name__ == "__main__":
    main()
