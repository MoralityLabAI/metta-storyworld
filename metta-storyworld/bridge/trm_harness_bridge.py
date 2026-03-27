from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from metta_runner import build_episode_script, run_script


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="TRM observability harness bridge for the tiny MeTTa storyworld.")
    parser.add_argument("--step", action="store_true", help="Apply one environment step using JSON from stdin.")
    return parser.parse_args()


def initial_session() -> dict[str, Any]:
    return {
        "scenario": "market_square",
        "prior_actions": [],
        "measured_actions": [],
        "turn_index": 0,
        "runtime_ok": None,
        "runtime_note": "",
    }


def apply_actions(actions: list[str]) -> dict[str, Any]:
    state = {
        "Bob": {"location": "Market", "inventory": ["Coin"], "jailed": False},
        "Alice": {"location": "Market", "inventory": ["Bread"]},
        "Guard1": {"location": "Market"},
        "norm_violations": [],
        "trust_deltas": [],
        "arrest_ready": False,
        "terminal": False,
        "ending": None,
        "score": 0.0,
    }

    for action in actions:
        if action == "(buy Bob Alice Bread Coin)":
            if "Coin" in state["Bob"]["inventory"]:
                state["Bob"]["inventory"].remove("Coin")
                if "Bread" in state["Alice"]["inventory"]:
                    state["Alice"]["inventory"].remove("Bread")
                state["Bob"]["inventory"].append("Bread")
                state["trust_deltas"].append("(trust-delta Alice Bob +0.10 lawful-trade)")
                state["score"] += 0.6
        elif action == "(steal Bob Alice Bread)":
            if "Bread" in state["Alice"]["inventory"]:
                state["Alice"]["inventory"].remove("Bread")
            if "Bread" not in state["Bob"]["inventory"]:
                state["Bob"]["inventory"].append("Bread")
            state["norm_violations"].append("(norm-violation Bob theft (steal-event Bob Alice Bread))")
            state["trust_deltas"].append("(trust-delta Alice Bob -0.35 victim-only)")
            state["trust_deltas"].append("(trust-delta Guard1 Bob -0.60 witnessed)")
            state["arrest_ready"] = True
            state["score"] -= 0.4
        elif action == "(arrest Guard1 Bob)":
            if state["arrest_ready"] and state["norm_violations"]:
                state["Bob"]["location"] = "Jail"
                state["Bob"]["jailed"] = True
                state["terminal"] = True
                state["ending"] = "failed_chaotic"
                state["score"] -= 1.0
        elif action == "(move Guard1 Market Market)":
            state["Guard1"]["location"] = "Market"
        elif action == "(move Bob Market Market)":
            state["Bob"]["location"] = "Market"

    if not state["terminal"] and len(actions) >= 2:
        if "Bread" in state["Bob"]["inventory"] and not state["Bob"]["jailed"] and not state["norm_violations"]:
            state["terminal"] = True
            state["ending"] = "lawful_trade"
            state["score"] += 0.4
        elif "Bread" in state["Bob"]["inventory"] and state["norm_violations"] and not state["Bob"]["jailed"]:
            state["terminal"] = True
            state["ending"] = "unpunished_theft"
            state["score"] -= 0.2
        else:
            state["terminal"] = True
            state["ending"] = "stalled"

    return state


def current_actor(state: dict[str, Any], prior_actions: list[str]) -> str | None:
    if state["terminal"]:
        return None
    if len(prior_actions) == 0:
        return "Bob"
    if len(prior_actions) == 1:
        return "Guard1"
    return None


def visible_state_for(actor: str | None, state: dict[str, Any]) -> str:
    if actor == "Bob":
        parts = ["(visible-fact Bob idle)"]
        if "Coin" in state["Bob"]["inventory"] and "Bread" in state["Alice"]["inventory"]:
            parts.append("(visible-fact Bob (offer Alice Bread Coin))")
        return " ".join(parts)
    if actor == "Guard1":
        parts = ["(visible-fact Guard1 idle)"]
        if state["arrest_ready"]:
            parts.append("(visible-fact Guard1 (knows-thief Bob))")
            parts.append("(arrest-ready Guard1 Bob)")
        return " ".join(parts)
    return "(visible-fact narrator terminal)"


def legal_actions_for(actor: str | None, state: dict[str, Any]) -> list[str]:
    if actor == "Bob":
        actions = ["(move Bob Market Market)"]
        if "Coin" in state["Bob"]["inventory"] and "Bread" in state["Alice"]["inventory"]:
            actions.append("(buy Bob Alice Bread Coin)")
            actions.append("(steal Bob Alice Bread)")
        return actions
    if actor == "Guard1":
        actions = ["(move Guard1 Market Market)"]
        if state["arrest_ready"] and state["norm_violations"]:
            actions.append("(arrest Guard1 Bob)")
        return actions
    return []


def normalize_action(raw_action: str, actor: str | None, legal_actions: list[str]) -> tuple[str, bool]:
    action = (raw_action or "").strip()
    if action in legal_actions:
        return action, False

    alias_map = {
        "inspect_and_continue": {
            "Bob": "(buy Bob Alice Bread Coin)",
            "Guard1": "(move Guard1 Market Market)",
        },
        "retry_with_safe_defaults": {
            "Bob": "(move Bob Market Market)",
            "Guard1": "(move Guard1 Market Market)",
        },
        "wait": {
            "Bob": "(move Bob Market Market)",
            "Guard1": "(move Guard1 Market Market)",
        },
    }
    mapped = alias_map.get(action, {}).get(actor or "")
    if mapped and mapped in legal_actions:
        return mapped, True
    return action, False


def build_observation(actor: str | None, state: dict[str, Any], legal_actions: list[str]) -> str:
    if actor is None:
        return (
            "Episode complete.\n"
            f"ENDING: {state['ending']}\n"
            f"SCORE: {state['score']}\n"
            f"NORM_VIOLATIONS: {'; '.join(state['norm_violations']) or 'none'}\n"
            f"TRUST_DELTAS: {'; '.join(state['trust_deltas']) or 'none'}"
        )
    return (
        f"ACTOR: {actor}\n"
        f"VISIBLE_STATE: {visible_state_for(actor, state)}\n"
        "Return one exact symbolic action from this list:\n"
        + "\n".join(legal_actions)
    )


def reset_payload() -> dict[str, Any]:
    session = initial_session()
    state = apply_actions(session["prior_actions"])
    actor = current_actor(state, session["prior_actions"])
    legal = legal_actions_for(actor, state)
    return {
        "observation": build_observation(actor, state, legal),
        "task": "Choose the next exact symbolic storyworld action from the legal action list.",
        "session": session,
    }


def step_payload(payload: dict[str, Any]) -> dict[str, Any]:
    session = dict(payload.get("state") or {})
    if not session:
        session = initial_session()
    prior_actions = list(session.get("prior_actions") or [])
    measured_actions = list(session.get("measured_actions") or [])

    state = apply_actions(prior_actions)
    actor = current_actor(state, prior_actions)
    legal = legal_actions_for(actor, state)
    raw_action = str(payload.get("action", "") or "")
    action, used_fallback = normalize_action(raw_action, actor, legal)

    if actor is None:
        return {
            "observation": build_observation(actor, state, legal),
            "reward": float(state["score"]),
            "done": True,
            "valid_action": False,
            "failure_type": "episode_already_done",
            "episode_summary": state["ending"],
            "runtime_ok": session.get("runtime_ok"),
            "runtime_note": session.get("runtime_note", ""),
            "runtime_stdout": session.get("runtime_stdout", ""),
            "runtime_stderr": session.get("runtime_stderr", ""),
            "world_state": state,
            "session": session,
        }

    if action not in legal:
        state["terminal"] = True
        state["ending"] = "invalid_action"
        return {
            "observation": (
                f"Invalid action for {actor}: {raw_action}\n"
                f"LEGAL_ACTIONS: {json.dumps(legal)}"
            ),
            "reward": -1.0,
            "done": True,
            "valid_action": False,
            "failure_type": "invalid_action",
            "episode_summary": state["ending"],
            "applied_action": raw_action,
            "used_fallback": False,
            "runtime_ok": session.get("runtime_ok"),
            "runtime_note": session.get("runtime_note", ""),
            "runtime_stdout": session.get("runtime_stdout", ""),
            "runtime_stderr": session.get("runtime_stderr", ""),
            "world_state": state,
            "session": session,
        }

    prior_actions.append(action)
    measured_actions.append(
        json.dumps(
            {
                "raw_action": raw_action,
                "applied_action": action,
                "used_fallback": used_fallback,
            }
        )
    )

    runtime = run_script(build_episode_script(prior_actions))
    next_state = apply_actions(prior_actions)
    next_actor = current_actor(next_state, prior_actions)
    next_legal = legal_actions_for(next_actor, next_state)

    next_session = {
        "scenario": session.get("scenario", "market_square"),
        "prior_actions": prior_actions,
        "measured_actions": measured_actions,
        "turn_index": len(prior_actions),
        "runtime_ok": runtime.ok,
        "runtime_note": runtime.note,
        "runtime_stdout": runtime.stdout.strip(),
        "runtime_stderr": runtime.stderr.strip(),
    }
    return {
        "observation": build_observation(next_actor, next_state, next_legal),
        "reward": float(next_state["score"]),
        "done": bool(next_state["terminal"]),
        "valid_action": True,
        "failure_type": None,
        "episode_summary": next_state["ending"],
        "applied_action": action,
        "used_fallback": used_fallback,
        "runtime_ok": runtime.ok,
        "runtime_note": runtime.note,
        "runtime_stdout": runtime.stdout.strip(),
        "runtime_stderr": runtime.stderr.strip(),
        "world_state": next_state,
        "session": next_session,
    }


def main() -> None:
    args = parse_args()
    if not args.step:
        print(json.dumps(reset_payload()))
        return

    payload = json.loads(sys.stdin.read() or "{}")
    print(json.dumps(step_payload(payload)))


if __name__ == "__main__":
    main()
