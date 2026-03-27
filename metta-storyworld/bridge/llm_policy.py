from __future__ import annotations


def propose_action(agent_name: str, visible_state: str) -> str:
    """Deterministic stub for the starter episode.

    Replace this function with an LLM-backed policy once prompts are built from
    MeTTa-derived visible state. Keep the contract narrow: input is a partial
    observation string, output is a symbolic action expression.
    """

    if agent_name == "Bob":
        return "(steal Bob Alice Bread)"
    if agent_name == "Guard1" and "arrest-ready Guard1 Bob" in visible_state:
        return "(arrest Guard1 Bob)"
    if agent_name == "Guard1":
        return "(move Guard1 Market Market)"
    if agent_name == "Alice":
        return "(move Alice Market Market)"
    raise ValueError(f"Unknown agent for policy stub: {agent_name}")
