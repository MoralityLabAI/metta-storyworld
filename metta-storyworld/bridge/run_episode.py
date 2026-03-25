from metta_runner import run_metta
from llm_policy import propose_action
from export_trace import append_trace

def main():
    bob_action = propose_action("Bob", "visible-state-placeholder")
    out1 = run_metta(f"!(step-world Bob {bob_action})")
    print(out1)
    append_trace({"agent": "Bob", "action": bob_action, "raw_output": out1})

    guard_action = propose_action("Guard1", "visible-state-placeholder")
    out2 = run_metta(f"!(step-world Guard1 {guard_action})")
    print(out2)
    append_trace({"agent": "Guard1", "action": guard_action, "raw_output": out2})

if __name__ == "__main__":
    main()
