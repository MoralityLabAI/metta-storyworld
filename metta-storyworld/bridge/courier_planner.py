"""Enumerate, compare, and replay bounded public courier plans in native MeTTa."""
from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import cache
from importlib.metadata import version
from itertools import permutations
from pathlib import Path

from hyperon import Environment, MeTTa

PLACES = 7
ISSUE, COLLECT, DELIVER, STOP = range(PLACES, PLACES + 4)
LABELS = {ISSUE: "IssuePermit", COLLECT: "Collect", DELIVER: "Deliver"}
MAX_MOVES = 12
RULES = Path(__file__).resolve().parents[1] / "engine" / "courier.metta"


@dataclass(frozen=True)
class State:
    place: int
    permit: bool = False
    cargo: int = 0


@dataclass(frozen=True)
class World:
    arcs: tuple[tuple[int, int, bool], ...]
    offices: tuple[int, ...]
    depots: tuple[int, ...]
    desk: int
    entry: int

    @property
    def initial(self) -> State:
        return State(self.entry)

    @property
    def source_sha256(self) -> str:
        raw = json.dumps((self.arcs, self.offices, self.depots, self.desk, self.entry), separators=(",", ":"))
        return hashlib.sha256(raw.encode()).hexdigest()

    def facts(self) -> list[str]:
        arcs = [f'(CourierArc Site{a} Site{b} {"PermitOnly" if gate else "Open"})' for a, b, gate in self.arcs]
        return [*arcs, *(f"(CourierPermitOffice Site{p})" for p in self.offices),
                *(f"(CourierDepot Site{p})" for p in self.depots), f"(CourierDesk Site{self.desk})"]


def state_atom(state: State) -> str:
    return (f'(CourierState Site{state.place} {"HasPermit" if state.permit else "NoPermit"} '
            f'{("Waiting", "Carrying", "Delivered")[state.cargo]})')


def action_atom(action: int) -> str:
    return f"(Move Site{action})" if 0 <= action < PLACES else LABELS[action]


def python_successors(world: World, state: State) -> dict[int, State]:
    """An independent public transition reference for the native kernel."""
    if state.cargo == 2:
        return {}
    edges = {b: State(b, state.permit, state.cargo) for a, b, gate in world.arcs
             if a == state.place and (not gate or state.permit)}
    if state.place in world.offices and not state.permit:
        edges[ISSUE] = State(state.place, True, state.cargo)
    if state.place in world.depots and state.cargo == 0:
        edges[COLLECT] = State(state.place, state.permit, 1)
    if state.place == world.desk and state.cargo == 1:
        edges[DELIVER] = State(state.place, state.permit, 2)
    return edges


class NativeCourier:
    """Scope mutable fact storage to one public world while states remain immutable."""

    def __init__(self, rule_source: str | None = None):
        if version("hyperon") != "0.2.10":
            raise ValueError("Courier receipts require Hyperon 0.2.10")
        self.source = RULES.read_text(encoding="utf-8") if rule_source is None else rule_source
        self.runtime = MeTTa(env_builder=Environment.custom_env(create_config=False, is_test=True))
        if self.runtime.run(self.source):
            raise ValueError("Courier rules must contain no eager commands")
        self.space = self.runtime.space()
        self.base_count = self.space.atom_count()
        self.current = None
        self.facts = []
        self.successor_calls = 0
        self.replay_calls = 0

    def query(self, world: World, expression: str) -> set[str]:
        if self.current != world:
            for atom in reversed(self.facts):
                self.space.remove_atom(atom)
            if self.space.atom_count() != self.base_count:
                raise ValueError("Courier facts survived their public world")
            self.facts = self.runtime.parse_all("\n".join(world.facts()))
            for atom in self.facts:
                self.space.add_atom(atom)
            self.current = world
        (answers,) = self.runtime.run("!" + expression)
        return {str(answer) for answer in answers}

    def checked_successors(self, world: World, state: State) -> dict[int, State]:
        expected = python_successors(world, state)
        self.successor_calls += 1
        actual = self.query(world, f"(CourierSuccessors {state_atom(state)})")
        if actual != {f"(CourierTransition {action_atom(action)} {state_atom(after)})" for action, after in expected.items()}:
            raise ValueError("Native courier successor set disagrees with the independent reference")
        return expected

    def verify_plan(self, world: World, actions: list[int]) -> dict:
        if len(actions) > MAX_MOVES or any(type(action) is not int or not 0 <= action < STOP for action in actions):
            raise ValueError("Courier replay accepts only bounded model action IDs before STOP")
        state = world.initial
        for action in actions:
            state = python_successors(world, state).get(action)
            if state is None:
                break
        path = " ".join(map(action_atom, actions))
        query = f"(ReplayCourierPlan {state_atom(world.initial)} ({path}))"
        self.replay_calls += 1
        answers = self.query(world, query)
        if answers != ({state_atom(state)} if state is not None else set()):
            raise ValueError("Native courier replay disagrees with the independent state projection")
        receipt = hashlib.sha256("\n".join((self.source, *world.facts(), query)).encode()).hexdigest()
        return {"route_valid": state is not None, "delivered": state is not None and state.cargo == 2,
                "native_states": sorted(answers), "native_input_sha256": receipt}


def graph_and_distances(world: World, successors) -> tuple[dict, dict]:
    """Explore reachable public states and reverse-search from every delivered state."""
    graph, parents = {}, defaultdict(set)
    queue = deque([world.initial])
    visited = {world.initial}
    while queue:
        state = queue.popleft()
        graph[state] = successors(world, state)
        for after in graph[state].values():
            parents[after].add(state)
            if after not in visited:
                visited.add(after)
                queue.append(after)
    distance = {state: 0 for state in graph if state.cargo == 2}
    queue.extend(distance)
    while queue:
        state = queue.popleft()
        for before in parents[state]:
            if before not in distance:
                distance[before] = distance[state] + 1
                queue.append(before)
    return graph, distance


def shortest_actions(state: State, graph: dict, distance: dict) -> tuple[int, ...]:
    if state not in distance:
        return ()
    if not distance[state]:
        return (STOP,)
    return tuple(sorted(action for action, after in graph[state].items()
                        if distance.get(after) == distance[state] - 1))


def relabel(arcs: tuple, order: tuple) -> tuple:
    return tuple(sorted((order[a], order[b], gate) for a, b, gate in arcs))


@cache
def topology(arcs: tuple) -> tuple:
    return min(relabel(arcs, order) for order in permutations(range(PLACES)))


@cache
def automorphisms(arcs: tuple) -> tuple:
    return tuple(order for order in permutations(range(PLACES)) if relabel(arcs, order) == arcs)


def source_world(arcs: tuple, name: str, ordinal: int, schema: str) -> tuple[World, tuple]:
    """Generate public role placements and a slot permutation with a semantic duplicate key."""
    rng = random.Random(f"{schema}/{name}/{ordinal}")
    offices = tuple(sorted(rng.sample(range(PLACES), 2)))
    depots = tuple(sorted(rng.sample(range(PLACES), 2)))
    desk, entry = rng.sample(range(PLACES), 2)
    order = tuple(rng.sample(range(PLACES), PLACES))
    signature = min((tuple(sorted(perm[i] for i in offices)), tuple(sorted(perm[i] for i in depots)),
                     perm[desk], perm[entry]) for perm in automorphisms(arcs))
    world = World(relabel(arcs, order), tuple(sorted(order[i] for i in offices)), tuple(sorted(order[i] for i in depots)),
                  order[desk], order[entry])
    return world, signature
