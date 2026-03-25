def propose_action(agent_name: str, visible_state: str) -> str:
    # Stub for now. Replace with OpenAI/local model/etc.
    if agent_name == "Bob":
        return "(steal Bob Alice Bread)"
    if agent_name == "Guard1":
        return "(arrest Guard1 Bob)"
    return "(move Alice Market Market)"
