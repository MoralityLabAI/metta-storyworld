"""INKY-METTA-02: harder MeTTa tasks, including simulation of this repository's storyworld engine.

v1 (metta_gym.py) saturated: vanilla Inky solved 46/48 held-out tasks, and both misses were clamp tasks
whose shown examples did not identify the bounds. v2 families:
  sw_sim   the prompt contains this repo's world, rule and engine MeTTa files; after a sequence of
           `step-world` actions, list the resulting owns / at / norm-violation / trust-delta facts.
           The reference is the real engine evaluated by Hyperon 0.2.10.
  eval2    predict results of harder programs: Cons/Nil list recursion, multi-equation nondeterminism,
           three-way conjunctive match, nested let
  define2  write list functions (sum, length, count-above, last) and clamp with boundary examples that
           identify the parameters; shown and hidden calls must match
  repair   fix a seeded bug in a MeTTa program so that shown and hidden calls match the reference
Shares parsing, the sandbox and the CLI contract with metta_gym.py (`generate`, `verify`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "bridge"))
import metta_gym as g1  # noqa: E402

PARTITION_BASE = {"train": 11_000_000, "dev": 12_000_000, "heldout": 13_000_000}
PRIMER = g1.PRIMER + (" Lists are built as `(Cons head tail)` ending in `Nil`. `(remove-atom &self a)` and "
                      "`(add-atom &self a)` edit the atom space; `(do e1 e2 ...)` evaluates each expression in turn.")


def engine_files() -> str:
    import metta_runner as mr
    return mr.build_load_script()


# ---- sw_sim -----------------------------------------------------------------------------------------
SW_AGENTS = ["Bob", "Alice", "Guard1"]
SW_OBJECTS = ["Bread", "Coin"]
SW_PLACES = ["Market", "Jail"]
QUERIES = {
    "owns": ("(match &self (owns $a $o) ($a $o))", "every (owns agent object) fact, as (agent object)"),
    "at": ("(match &self (at $a $p) ($a $p))", "every (at agent place) fact, as (agent place)"),
    "violations": ("(match &self (norm-violation $a $l $e) ($a $l))", "every norm-violation fact, as (agent label)"),
    "trust": ("(match &self (trust-delta $a $b $d $w) ($a $b $d))", "every trust-delta fact, as (from to delta)"),
}


def random_action(r):
    k = r.choice(["buy", "steal", "move", "arrest"])
    a, b = r.sample(SW_AGENTS, 2)
    if k == "buy":
        return f"(buy {a} {b} {r.choice(SW_OBJECTS)} {r.choice(SW_OBJECTS)})"
    if k == "steal":
        return f"(steal {a} {b} {r.choice(SW_OBJECTS)})"  # rule order: thief victim object
    if k == "move":
        return f"(move {a} {r.choice(SW_PLACES)} {r.choice(SW_PLACES)})"
    return f"(arrest {a} {b})"


def run_engine(actions, query):
    from hyperon import MeTTa
    m = MeTTa()
    m.run(engine_files())
    for act in actions:
        m.run(f"!(step-world {act.split()[1].rstrip(')')} {act})")
    return sorted(str(x) for x in m.run(f"!{query}")[0])


def gen_sw_sim(r):
    acts = [random_action(r) for _ in range(r.randint(2, 4))]
    qname = r.choice(sorted(QUERIES))
    query, desc = QUERIES[qname]
    res = run_engine(acts, query)
    if not res and r.random() < 0.75:  # keep EMPTY answers to a minority so guessing EMPTY does not pay
        return gen_sw_sim(r)
    prog = engine_files()
    steps = "\n".join(f"!(step-world {a.split()[1]} {a})" for a in acts)
    prompt = (f"{PRIMER}\nBelow is the complete MeTTa source of a storyworld engine (world facts, rules and step "
              f"logic), loaded into one atom space.\n```metta\n{prog}\n```\nThese steps are then evaluated in order:\n"
              f"```metta\n{steps}\n```\nAfter the last step, list {desc}. Simulate the MeTTa rules exactly as written, "
              "including any argument order they use." + g1.SUFFIX_EVAL)
    return prompt, ", ".join(res) if res else "EMPTY", {"actions": acts, "query": qname, "results": res}


# ---- eval2 ------------------------------------------------------------------------------------------
def cons(xs):
    out = "Nil"
    for x in reversed(xs):
        out = f"(Cons {x} {out})"
    return out


def gen_eval2(r):
    kind = r.choice(["list_sum_map", "nondet_equations", "triple_match", "nested_let_if", "list_filter_len"])
    if kind == "list_sum_map":
        xs = [r.randint(1, 9) for _ in range(r.randint(3, 5))]
        k = r.randint(2, 4)
        prog = (f"(= (scale Nil) Nil)\n(= (scale (Cons $h $t)) (Cons (* {k} $h) (scale $t)))\n"
                f"(= (total Nil) 0)\n(= (total (Cons $h $t)) (+ $h (total $t)))\n!(total (scale {cons(xs)}))")
    elif kind == "nondet_equations":
        a, b, c = r.sample(range(1, 9), 3)
        prog = f"(= (pick) {a})\n(= (pick) {b})\n(= (pick) {c})\n(= (bump $x) (+ $x 10))\n!(bump (pick))"
    elif kind == "triple_match":
        facts = set()
        for _ in range(r.randint(6, 9)):
            facts.add(f"(owns {r.choice(g1.AGENTS)} {r.choice(g1.ITEMS)})")
        for it in g1.ITEMS:
            facts.add(f"(at {it} {r.choice(g1.PLACES)})")
        for _ in range(r.randint(4, 7)):
            a, b = r.sample(g1.AGENTS, 2)
            facts.add(f"(trusts {a} {b})")
        place = r.choice(g1.PLACES)
        prog = "\n".join(sorted(facts)) + f"\n!(match &self (, (trusts $a $b) (owns $b $i) (at $i {place})) ($a $i))"
    elif kind == "nested_let_if":
        a, b, c = r.randint(1, 20), r.randint(1, 20), r.randint(1, 10)
        prog = (f"!(let $x (+ {a} {c}) (let $y (if (> $x {b}) (- $x {b}) (- {b} $x)) (if (== $y {c}) same (* $y 2))))")
    else:
        xs = [r.randint(0, 12) for _ in range(r.randint(4, 6))]
        t = r.randint(3, 9)
        prog = (f"(= (keep Nil) Nil)\n(= (keep (Cons $h $t)) (if (> $h {t}) (Cons $h (keep $t)) (keep $t)))\n"
                f"(= (len Nil) 0)\n(= (len (Cons $h $t)) (+ 1 (len $t)))\n!(len (keep {cons(xs)}))")
    res = g1.run_metta(prog)[-1]
    if kind == "triple_match" and not res:  # empty answers would be guessable; redraw (same rng stream)
        return gen_eval2(r)
    prompt = (f"{PRIMER}\nWhat does this MeTTa program return for its final `!` expression? If it returns several "
              f"results, list them all (order does not matter).\n```metta\n{prog}\n```" + g1.SUFFIX_EVAL)
    return prompt, ", ".join(sorted(res)) if res else "EMPTY", {"kind": kind, "program": prog, "results": sorted(res)}


# ---- define2 and repair ------------------------------------------------------------------------------------
def list_cases(r, n=7):
    return [[r.randint(0, 9) for _ in range(r.randint(0, 5))] for _ in range(n)]


DEFINE2 = {
    "sum_list": ("(= (sum-list Nil) 0)\n(= (sum-list (Cons $h $t)) (+ $h (sum-list $t)))", "sum-list",
                 "`sum-list` returns the sum of a Cons/Nil list of integers."),
    "count_above": ("(= (count-above $k Nil) 0)\n(= (count-above $k (Cons $h $t)) (if (> $h $k) (+ 1 (count-above $k $t)) (count-above $k $t)))",
                    "count-above", "`count-above` counts list elements strictly greater than the first argument."),
    "last": ("(= (last (Cons $h Nil)) $h)\n(= (last (Cons $h (Cons $a $b))) (last (Cons $a $b)))", "last",
             "`last` returns the final element of a non-empty Cons/Nil list."),
    "clamp": ("(= (clamp $x) (if (< $x {lo}) {lo} (if (> $x {hi}) {hi} $x)))", "clamp",
              "`clamp` limits an integer to a fixed closed range."),
}


def define_calls(r, name, lo=0, hi=0):
    if name == "clamp":
        shown = [lo - 2, lo - 1, lo, lo + 1, hi - 1, hi, hi + 1, hi + 3]  # pins both bounds
        hidden = [lo - 7, hi + 9, (lo + hi) // 2, lo + 2]
        return [f"(clamp {x})" for x in shown], [f"(clamp {x})" for x in hidden]
    if name == "count_above":
        cs = [(r.randint(0, 6), xs) for xs in list_cases(r, 10)]
        calls = [f"(count-above {k} {cons(xs)})" for k, xs in cs]
    elif name == "last":
        calls = [f"(last {cons(xs or [r.randint(0, 9)])})" for xs in list_cases(r, 9)]
    else:
        calls = [f"(sum-list {cons(xs)})" for xs in list_cases(r, 9)]
    return calls[:5], calls[5:]


def gen_define2(r):
    name = r.choice(sorted(DEFINE2))
    tmpl, fn, desc = DEFINE2[name]
    lo, hi = r.randint(-3, 4), r.randint(8, 14)
    ref = tmpl.format(lo=lo, hi=hi)
    shown, hidden = define_calls(r, name, lo, hi)
    calls = shown + hidden
    outs = [g1.run_metta(ref + f"\n!{c}")[-1] for c in calls]
    ex = "\n".join(f"{c} -> {', '.join(o)}" for c, o in zip(shown, outs))
    prompt = (f"{PRIMER}\nDefine the MeTTa function described below so that it reproduces these evaluations exactly. "
              f"{desc}\n{ex}\nYour definitions will be loaded into a fresh space and called on other inputs as well. "
              "Define every helper you use." + g1.SUFFIX_CODE)
    return prompt, ref, {"spec": name, "calls": calls, "outputs": outs, "hidden": list(range(len(shown), len(calls))),
                         "shown": list(range(len(shown)))}


# ---- targeted define training set (INKY-METTA-03) ----------------------------------------------------
# Six list functions that never appear in held-out, plus fresh instances of the four define2 specs.
EXTRA_DEFINE = {
    "max_list": ("(= (max-list (Cons $h Nil)) $h)\n(= (max-list (Cons $h (Cons $a $b))) "
                 "(let $m (max-list (Cons $a $b)) (if (> $h $m) $h $m)))", "max-list",
                 "`max-list` returns the largest element of a non-empty Cons/Nil list of integers.", True),
    "contains": ("(= (contains $x Nil) False)\n(= (contains $x (Cons $h $t)) (if (== $x $h) True (contains $x $t)))",
                 "contains", "`contains` says whether the first argument occurs in the list.", False),
    "double_all": ("(= (double-all Nil) Nil)\n(= (double-all (Cons $h $t)) (Cons (* 2 $h) (double-all $t)))",
                   "double-all", "`double-all` doubles every element of a Cons/Nil list.", False),
    "append": ("(= (append Nil $ys) $ys)\n(= (append (Cons $h $t) $ys) (Cons $h (append $t $ys)))", "append",
               "`append` concatenates two Cons/Nil lists.", False),
    "product_list": ("(= (product-list Nil) 1)\n(= (product-list (Cons $h $t)) (* $h (product-list $t)))",
                     "product-list", "`product-list` multiplies the elements of a Cons/Nil list (1 for Nil).", False),
    "len_list": ("(= (len-list Nil) 0)\n(= (len-list (Cons $h $t)) (+ 1 (len-list $t)))", "len-list",
                 "`len-list` returns the number of elements of a Cons/Nil list.", False),
}
IDIOM = ("MeTTa functions over Cons/Nil lists are written as separate equations whose heads pattern-match the "
         "argument: one equation for Nil and one for (Cons $h $t). MeTTa has no car or cdr, and (match &self ...) "
         "queries the atom space rather than a list argument.")


def extra_calls(r, name):
    cases = list_cases(r, 10)
    if name == "max_list":
        return [f"(max-list {cons(xs or [r.randint(0, 9)])})" for xs in cases]
    if name == "contains":
        return [f"(contains {r.randint(0, 9)} {cons(xs)})" for xs in cases]
    if name == "append":
        return [f"(append {cons(xs)} {cons(ys)})" for xs, ys in zip(cases, list_cases(r, 10))]
    fn = EXTRA_DEFINE[name][1]
    return [f"({fn} {cons(xs)})" for xs in cases]


def gen_define_train(r):
    """Training-only define task: 60% extra list functions, 40% fresh instances of the held-out define2 specs."""
    if r.random() < 0.4:
        return gen_define2(r)
    name = r.choice(sorted(EXTRA_DEFINE))
    ref, fn, desc, _ = EXTRA_DEFINE[name]
    calls = extra_calls(r, name)
    outs = [g1.run_metta(ref + f"\n!{c}")[-1] for c in calls]
    shown = list(range(5))
    ex = "\n".join(f"{calls[i]} -> {', '.join(outs[i])}" for i in shown)
    prompt = (f"{PRIMER}\nDefine the MeTTa function described below so that it reproduces these evaluations exactly. "
              f"{desc}\n{ex}\nYour definitions will be loaded into a fresh space and called on other inputs as well. "
              "Define every helper you use." + g1.SUFFIX_CODE)
    return prompt, ref, {"spec": name, "calls": calls, "outputs": outs, "hidden": list(range(5, len(calls))), "shown": shown}


def generate_define_train(out: Path, n: int, exclude: list[Path]) -> dict:
    used = set()
    for p in exclude:
        used |= {json.loads(x)["task_id"] for x in p.read_text(encoding="utf-8").splitlines() if x.strip()}
    rows, off = [], 0
    while len(rows) < n and off < n * 20:
        r = random.Random((PARTITION_BASE["train"] + 500_000 + off) * 104729 + 99)
        prompt, answer, cert = gen_define_train(r)
        tid = g1.semantic_id("define2", [cert["spec"], cert["calls"]])
        off += 1
        if tid in used:
            continue
        used.add(tid)
        rows.append({"task_id": tid, "family": "define2", "verify_as": "define", "partition": "train",
                     "source_root": PARTITION_BASE["train"] + 500_000 + off, "generator": "inky_metta_gym2.define_train",
                     "generator_version": "v3", "verifier": "metta_define.v1", "prompt": prompt, "answer": answer,
                     "certificate": cert, "hyperon": "0.2.10", "heldout_spec": cert["spec"] in DEFINE2})
    out.write_text("".join(json.dumps(t) + "\n" for t in rows), encoding="utf-8", newline="\n")
    return {"n": len(rows), "specs": dict(Counter(t["certificate"]["spec"] for t in rows)),
            "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}


BUGS = [("(== $n 0) 1", "(== $n 1) 1"), ("(* $n (fact (- $n 1)))", "(* $n (fact (- $n 2)))"),
        ("(+ $h (sum-list $t))", "(+ $h (sum-list $h))"), ("(> $h $k)", "(< $h $k)"), ("(+ 1 (len $t))", "(+ 2 (len $t))")]
REPAIR_SOURCES = [
    ("fact", "(= (fact $n) (if (== $n 0) 1 (* $n (fact (- $n 1)))))", lambda r: [f"(fact {x})" for x in range(0, 7)]),
    ("sum-list", DEFINE2["sum_list"][0], lambda r: [f"(sum-list {cons(xs)})" for xs in list_cases(r, 7)]),
    ("count-above", DEFINE2["count_above"][0], lambda r: [f"(count-above {r.randint(0, 6)} {cons(xs)})" for xs in list_cases(r, 7)]),
    ("len", "(= (len Nil) 0)\n(= (len (Cons $h $t)) (+ 1 (len $t)))", lambda r: [f"(len {cons(xs)})" for xs in list_cases(r, 7)]),
]


def gen_repair(r):
    for _ in range(50):
        name, src, calls_fn = r.choice(REPAIR_SOURCES)
        bugs = [b for b in BUGS if b[0] in src]
        if bugs:
            break
    good, bad = r.choice(bugs)
    buggy = src.replace(good, bad, 1)
    calls = calls_fn(r)
    outs = [g1.run_metta(src + f"\n!{c}")[-1] for c in calls]
    shown = list(range(4))
    ex = "\n".join(f"{calls[i]} -> {', '.join(outs[i])}" for i in shown)
    prompt = (f"{PRIMER}\nThis MeTTa program has one bug.\n```metta\n{buggy}\n```\nThe correct program gives:\n{ex}\n"
              "Return the corrected program. It will be called on other inputs as well." + g1.SUFFIX_CODE)
    return prompt, src, {"spec": f"repair:{name}", "buggy": buggy, "calls": calls, "outputs": outs,
                         "hidden": list(range(4, len(calls))), "shown": shown}


GENERATORS = {"sw_sim": gen_sw_sim, "eval2": gen_eval2, "define2": gen_define2, "repair": gen_repair}
VERIFY_AS = {"sw_sim": "eval", "eval2": "eval", "define2": "define", "repair": "define"}


def make_task(family, root, partition):
    r = random.Random(root * 104729 + list(GENERATORS).index(family))
    prompt, answer, cert = GENERATORS[family](r)
    content = {"sw_sim": lambda: [cert["actions"], cert["query"]], "eval2": lambda: cert["program"],
               "define2": lambda: [cert["spec"], cert["calls"]], "repair": lambda: [cert["buggy"], cert["calls"]]}[family]()
    return {"task_id": g1.semantic_id(family, content), "family": family, "verify_as": VERIFY_AS[family],
            "partition": partition, "source_root": root, "source_world": f"{family}:{root}",
            "generator": f"inky_metta_gym2.{family}", "generator_version": "v2", "verifier": f"metta_{VERIFY_AS[family]}.v1",
            "prompt": prompt, "answer": answer, "certificate": cert, "hyperon": "0.2.10"}


def verify(task, text):
    t = dict(task)
    t["family"] = task.get("verify_as", task["family"])
    return g1.verify(t, text)


def generate(out: Path, counts: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    used, summary = set(), {}
    for part in ("heldout", "dev", "train"):
        rows = []
        for fam in GENERATORS:
            got, off = 0, 0
            while got < counts[part] and off < counts[part] * 40:
                t = make_task(fam, PARTITION_BASE[part] + off, part)
                off += 1
                if t["task_id"] in used:
                    continue
                used.add(t["task_id"])
                rows.append(t)
                got += 1
        (out / f"tasks_{part}.jsonl").write_text("".join(json.dumps(t) + "\n" for t in rows), encoding="utf-8", newline="\n")
        summary[part] = dict(Counter(t["family"] for t in rows))
    man = {"schema": "inky-metta-02.tasks.v1", "counts": summary, "hyperon": "0.2.10",
           "engine_files_sha256": hashlib.sha256(engine_files().encode()).hexdigest()}
    for part in ("heldout", "dev", "train"):
        man[f"{part}_sha256"] = hashlib.sha256((out / f"tasks_{part}.jsonl").read_bytes()).hexdigest()
    (out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8", newline="\n")
    return man


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    gp = sub.add_parser("generate")
    gp.add_argument("--out", type=Path, required=True)
    gp.add_argument("--counts", nargs="*", default=["train=24", "dev=6", "heldout=12"])
    sub.add_parser("verify")
    dt = sub.add_parser("generate-define-train")
    dt.add_argument("--out", type=Path, required=True)
    dt.add_argument("--n", type=int, default=160)
    dt.add_argument("--exclude", type=Path, nargs="+", required=True)
    a = ap.parse_args()
    if a.cmd == "generate-define-train":
        print(json.dumps(generate_define_train(a.out, a.n, a.exclude)))
        return
    if a.cmd == "generate":
        print(json.dumps(generate(a.out, {k: int(v) for k, v in (x.split("=") for x in a.counts)})))
        return
    for line in sys.stdin:
        if line.strip():
            req = json.loads(line)
            sys.stdout.write(json.dumps(verify(req["task"], req["text"])) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
