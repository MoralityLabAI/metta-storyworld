"""INKY-METTA-01: verifier-backed MeTTa tasks for adapter-training Inkling-2-Mini.

Families (references are computed by Hyperon itself at generation time):
  eval     predict the result of evaluating a generated MeTTa program (let, user functions, recursion,
           if, match over facts, superpose); answer `ANSWER: <results>` (multiset compare)
  query    given a storyworld-style fact base and a plain-English question, write one MeTTa expression;
           the expression is executed against the facts and its result multiset must equal the reference
  define   write MeTTa function definitions satisfying examples; hidden calls must match the reference
Model-written MeTTa (query, define) runs only in a separate process (`sandbox_exec.py`) under a Windows
Job Object memory cap and a wall-clock timeout, after a blocklist rejects Python-bridge and module forms.

CLI (Windows Python with hyperon 0.2.10):
  python metta_gym.py generate --out DIR [--counts train=96 dev=24 heldout=48]
  python metta_gym.py verify < requests.jsonl > results.jsonl     # {"task": {...}, "text": "..."} per line
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTITION_BASE = {"train": 1_000_000, "dev": 2_000_000, "heldout": 3_000_000}
SUFFIX_EVAL = "\nFinish with a separate final line: ANSWER: <results separated by commas, or EMPTY>"
SUFFIX_CODE = ("\nFinish with your final MeTTa code in one fenced block:\n```metta\n<code>\n```")
PRIMER = (
    "MeTTa notes: `(= (f $x) body)` defines a function; `!expr` evaluates; `$x` is a variable; "
    "`(let $v expr body)`, `(if cond then else)`, `(== a b)`, arithmetic `(+ a b)` `(- a b)` `(* a b)`; "
    "`(match &self pattern template)` returns one result per fact matching pattern; `(, p1 p2)` conjoins patterns; "
    "`(superpose (a b c))` returns a, b and c as separate results; `(collapse expr)` gathers results into one tuple."
)
BLOCK = re.compile(r"py-atom|py-dot|py-list|py-dict|py-tuple|py-chain|import!|include|bind!|register-module!|"
                   r"git-module!|pragma!|load-ascii|load-file|catch|trace!|println!|new-state|change-state!", re.I)


def semantic_id(family, content) -> str:
    return family + "-" + hashlib.sha256(json.dumps([family, content], sort_keys=True).encode()).hexdigest()[:20]


def run_metta(program: str) -> list[list[str]]:
    from hyperon import MeTTa
    return [[str(a) for a in r] for r in MeTTa().run(program)]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


# ---- generators --------------------------------------------------------------------------------------
AGENTS = ["Alice", "Bob", "Carol", "Dara", "Eli", "Fen", "Guard1", "Guard2"]
ITEMS = ["Bread", "Coin", "Key", "Lamp", "Map", "Rope", "Seal", "Wine"]
PLACES = ["Market", "Jail", "Dock", "Tower", "Inn"]


def gen_eval(r: random.Random) -> tuple[str, str, dict]:
    kind = r.choice(["arith_let", "functions", "recursion", "match", "superpose", "if_chain"])
    if kind == "arith_let":
        a, b, c = r.randint(1, 9), r.randint(1, 9), r.randint(2, 6)
        prog = f"!(let $x (+ {a} {b}) (let $y (* $x {c}) (- $y {a})))"
    elif kind == "functions":
        a, b, x = r.randint(1, 9), r.randint(2, 5), r.randint(1, 9)
        prog = f"(= (f $x) (+ $x {a}))\n(= (g $x) (* (f $x) {b}))\n(= (h $x) (g (f $x)))\n!(h {x})"
    elif kind == "recursion":
        n = r.randint(3, 7)
        which = r.choice(["fact", "sumto", "pow2"])
        body = {"fact": "(if (== $n 0) 1 (* $n (fact (- $n 1))))",
                "sumto": "(if (== $n 0) 0 (+ $n (sumto (- $n 1))))",
                "pow2": "(if (== $n 0) 1 (* 2 (pow2 (- $n 1))))"}[which]
        prog = f"(= ({which} $n) {body})\n!({which} {n})"
    elif kind == "match":
        facts = set()
        for _ in range(r.randint(5, 9)):
            facts.add(f"(owns {r.choice(AGENTS)} {r.choice(ITEMS)})")
        for it in ITEMS:
            if r.random() < 0.6:
                facts.add(f"(at {it} {r.choice(PLACES)})")
        place = r.choice(PLACES)
        prog = "\n".join(sorted(facts)) + f"\n!(match &self (, (owns $a $i) (at $i {place})) ($a $i))"
    elif kind == "superpose":
        xs = r.sample(range(1, 10), r.randint(3, 4))
        k = r.randint(1, 5)
        prog = f"!(* {k} (superpose ({' '.join(map(str, xs))})))"
    else:
        x = r.randint(-5, 15)
        t1, t2 = r.randint(0, 10), r.randint(0, 10)
        prog = (f"(= (classify $x) (if (< $x {t1}) low (if (< $x {t1 + t2 + 1}) mid high)))\n!(classify {x})")
    res = run_metta(prog)[-1]
    answer = ", ".join(sorted(res)) if res else "EMPTY"
    prompt = (f"{PRIMER}\nWhat does this MeTTa program return for its final `!` expression? If it returns several "
              f"results, list them all (order does not matter).\n```metta\n{prog}\n```" + SUFFIX_EVAL)
    return prompt, answer, {"kind": kind, "program": prog, "results": sorted(res)}


def gen_kb(r: random.Random) -> list[str]:
    facts = set()
    for _ in range(r.randint(6, 10)):
        facts.add(f"(owns {r.choice(AGENTS)} {r.choice(ITEMS)})")
    for it in ITEMS:
        if r.random() < 0.7:
            facts.add(f"(at {it} {r.choice(PLACES)})")
    for _ in range(r.randint(3, 6)):
        a, b = r.sample(AGENTS, 2)
        facts.add(f"(trusts {a} {b})")
    return sorted(facts)


QUERY_TEMPLATES = [
    ("Which items does {A} own?", "(match &self (owns {A} $i) $i)"),
    ("Who owns an item located at {P}?", "(match &self (, (owns $a $i) (at $i {P})) $a)"),
    ("Which agents does {A} trust?", "(match &self (trusts {A} $b) $b)"),
    ("Who trusts someone who owns {I}?", "(match &self (, (trusts $a $b) (owns $b {I})) $a)"),
    ("Where are the items that {A} owns located?", "(match &self (, (owns {A} $i) (at $i $p)) $p)"),
]


def gen_query(r: random.Random) -> tuple[str, str, dict]:
    for _ in range(100):
        kb = gen_kb(r)
        q, ref = r.choice(QUERY_TEMPLATES)
        fill = {"A": r.choice(AGENTS), "P": r.choice(PLACES), "I": r.choice(ITEMS)}
        q, ref = q.format(**fill), ref.format(**fill)
        res = run_metta("\n".join(kb) + f"\n!{ref}")[-1]
        if res:  # non-empty answers only, so EMPTY guesses cannot score
            break
    prompt = (f"{PRIMER}\nThe atom space contains exactly these facts:\n```metta\n" + "\n".join(kb) + "\n```\n"
              f"Question: {q}\nWrite one MeTTa expression (without the leading !) whose results answer the question, "
              "one result per answer (duplicates allowed). It will be evaluated as !<your expression> against these facts."
              + SUFFIX_CODE)
    return prompt, ref, {"kb": kb, "question": q, "results": sorted(res)}


DEFINE_SPECS = [
    ("affine", "(= (f $x) (+ (* {a} $x) {b}))", "f", lambda a, b: [f"(f {x})" for x in range(0, 9)]),
    ("max2", "(= (mx $a $b) (if (> $a $b) $a $b))", "mx", lambda a, b: [f"(mx {x} {y})" for x, y in [(1, 5), (7, 2), (3, 3), (-1, -4), (8, 9), (0, 0)]]),
    ("sumto", "(= (s $n) (if (== $n 0) 0 (+ $n (s (- $n 1)))))", "s", lambda a, b: [f"(s {x})" for x in range(0, 8)]),
    ("scaled_fact", "(= (fact $n) (if (== $n 0) 1 (* $n (fact (- $n 1)))))\n(= (g $n) (* {a} (fact $n)))", "g",
     lambda a, b: [f"(g {x})" for x in range(0, 6)]),
    ("clamp", "(= (clamp $x) (if (< $x {b}) {b} (if (> $x {c}) {c} $x)))", "clamp",
     lambda a, b: [f"(clamp {x})" for x in range(-3, 15, 2)]),
]


def gen_define(r: random.Random) -> tuple[str, str, dict]:
    name, tmpl, fn, calls_fn = r.choice(DEFINE_SPECS)
    a, b = r.randint(2, 5), r.randint(0, 4)
    c = b + r.randint(3, 8)
    ref_def = tmpl.format(a=a, b=b, c=c)
    calls = calls_fn(a, b)
    outs = [run_metta(ref_def + f"\n!{call}")[-1] for call in calls]
    shown = r.sample(range(len(calls)), max(3, len(calls) // 2))
    hidden = [i for i in range(len(calls)) if i not in shown]
    examples = "\n".join(f"{calls[i]} -> {', '.join(outs[i])}" for i in sorted(shown))
    desc = {"affine": f"`f` is an affine function of an integer.",
            "max2": "`mx` returns the larger of two integers.",
            "sumto": "`s` returns the sum 0 + 1 + ... + n for a non-negative integer n (use recursion).",
            "scaled_fact": f"`g` returns {a} times the factorial of a non-negative integer.",
            "clamp": "`clamp` limits an integer to a fixed range."}[name]
    prompt = (f"{PRIMER}\nDefine the MeTTa function described below so that it reproduces these example evaluations "
              f"exactly. {desc}\n{examples}\nYour definitions will be loaded into a fresh space and called on other "
              "inputs as well. Define every helper you use." + SUFFIX_CODE)
    return prompt, ref_def, {"spec": name, "calls": calls, "outputs": outs, "hidden": hidden, "shown": sorted(shown)}


GENERATORS = {"eval": gen_eval, "query": gen_query, "define": gen_define}


def make_task(family: str, root: int, partition: str) -> dict:
    r = random.Random(root * 7919 + {"eval": 1, "query": 2, "define": 3}[family])
    prompt, answer, cert = GENERATORS[family](r)
    content = {"eval": lambda: cert["program"], "query": lambda: [cert["kb"], cert["question"]],
               "define": lambda: [cert["spec"], cert["outputs"]]}[family]()
    return {"task_id": semantic_id(family, content), "family": family, "partition": partition, "source_root": root,
            "source_world": f"{family}:{root}", "generator": f"inky_metta_gym.{family}", "generator_version": "v1",
            "verifier": f"metta_{family}.v1", "prompt": prompt, "answer": answer, "certificate": cert,
            "hyperon": "0.2.10"}


def generate(out: Path, counts: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    used, summary = set(), {}
    for part in ("heldout", "dev", "train"):  # held-out first: training never displaces a held-out problem
        rows = []
        for fam in GENERATORS:
            got, off = 0, 0
            while got < counts[part] and off < counts[part] * 30:
                t = make_task(fam, PARTITION_BASE[part] + off, part)
                off += 1
                if t["task_id"] in used:
                    continue
                used.add(t["task_id"])
                rows.append(t)
                got += 1
        (out / f"tasks_{part}.jsonl").write_text("".join(json.dumps(t) + "\n" for t in rows), encoding="utf-8", newline="\n")
        summary[part] = dict(Counter(t["family"] for t in rows))
    man = {"schema": "inky-metta-01.tasks.v1", "counts": summary, "hyperon": "0.2.10",
           "partition_rule": "root ranges per partition; heldout generated first; semantic-id dedupe across partitions"}
    for part in ("heldout", "dev", "train"):
        man[f"{part}_sha256"] = hashlib.sha256((out / f"tasks_{part}.jsonl").read_bytes()).hexdigest()
    (out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8", newline="\n")
    return man


# ---- answer parsing and verification --------------------------------------------------------------------
def final_answer_line(text: str):
    m = re.findall(r"(?m)^ANSWER:[ \t]*(.+?)[ \t]*$", text or "")
    return m[-1] if m else None


def final_code_block(text: str):
    blocks = re.findall(r"```(?:metta)?[ \t]*\n(.*?)```", text or "", re.S)
    return blocks[-1].strip() if blocks else None


def repeated(text: str, n=8, k=5) -> bool:
    w = (text or "").split()
    c = Counter(tuple(w[i:i + n]) for i in range(max(0, len(w) - n + 1)))
    return any(v >= k for v in c.values())


def sandbox_run(program: str, timeout: float = 10.0) -> dict:
    """Execute model-written MeTTa in a fresh process under a 512 MiB Job Object and a timeout."""
    if BLOCK.search(program):
        return {"ok": False, "error": "blocked_form"}
    if len(program) > 4000:
        return {"ok": False, "error": "too_long"}
    try:
        proc = subprocess.run([sys.executable, "-I", str(HERE / "sandbox_exec.py")], input=program, text=True,
                              capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"ok": False, "error": "no_output", "stderr_tail": proc.stderr[-200:]}


def verify(task: dict, text: str) -> dict:
    fam, cert = task["family"], task["certificate"]
    out = {"completed": False, "correct": False, "repetition": repeated(text), "parsed": None, "error": None}
    if fam == "eval":
        a = final_answer_line(text)
        out["parsed"] = a
        if a is None:
            return out
        out["completed"] = True
        got = [] if a.strip().upper() == "EMPTY" else sorted(norm(x) for x in a.split(","))
        out["correct"] = (got == sorted(norm(x) for x in cert["results"])) and not out["repetition"]
        return out
    code = final_code_block(text)
    out["parsed"] = code
    if code is None:
        return out
    out["completed"] = True
    if fam == "query":
        expr = code.strip()
        if expr.startswith("!"):
            expr = expr[1:].strip()
        if "\n" in expr or expr.count("(") != expr.count(")"):
            out["error"] = "not_single_expression"
            return out
        res = sandbox_run("\n".join(cert["kb"]) + f"\n!{expr}")
        if not res.get("ok"):
            out["error"] = res.get("error")
            return out
        got = sorted(norm(x) for x in res["results"][-1]) if res["results"] else []
        out["correct"] = got == sorted(norm(x) for x in cert["results"]) and not out["repetition"]
        return out
    # define: model definitions + every call (shown and hidden) must reproduce reference outputs
    prog = code.replace("!(", ";!(")  # model-side ! lines are disabled; we issue the calls ourselves
    calls = "\n".join(f"!{c}" for c in cert["calls"])
    res = sandbox_run(prog + "\n" + calls)
    if not res.get("ok"):
        out["error"] = res.get("error")
        return out
    got = res["results"][-len(cert["calls"]):] if len(res["results"]) >= len(cert["calls"]) else None
    want = cert["outputs"]
    out["correct"] = (got is not None and all(sorted(map(norm, g)) == sorted(map(norm, w)) for g, w in zip(got, want))
                      and not out["repetition"])
    out["hidden_correct"] = got is not None and all(sorted(map(norm, got[i])) == sorted(map(norm, want[i])) for i in cert["hidden"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--counts", nargs="*", default=["train=32", "dev=8", "heldout=16"])
    sub.add_parser("verify")
    a = ap.parse_args()
    if a.cmd == "generate":
        counts = {k: int(v) for k, v in (x.split("=") for x in a.counts)}
        print(json.dumps(generate(a.out, counts)))
        return
    for line in sys.stdin:
        if line.strip():
            req = json.loads(line)
            sys.stdout.write(json.dumps(verify(req["task"], req["text"])) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
