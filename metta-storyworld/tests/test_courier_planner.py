from bridge.courier_planner import (
    COLLECT,
    DELIVER,
    ISSUE,
    STOP,
    NativeCourier,
    State,
    World,
    graph_and_distances,
    python_successors,
    shortest_actions,
)


def test_native_courier_replays_an_entire_credential_gated_route():
    world = World(((0, 1, False), (1, 2, True), (2, 3, False)), (1,), (2,), 3, 0)
    native = NativeCourier()
    graph, distance = graph_and_distances(world, native.checked_successors)
    assert graph[State(1)] == {ISSUE: State(1, True)}
    path = [1, ISSUE, 2, COLLECT, 3, DELIVER]
    assert distance[world.initial] == len(path)
    valid = native.verify_plan(world, path)
    assert valid["delivered"] and valid["native_states"] == ["(CourierState Site3 HasPermit Delivered)"]
    assert not native.verify_plan(world, [1, 2])["route_valid"]
    assert not native.verify_plan(world, [1, ISSUE, 2])["delivered"]
    assert not native.verify_plan(world, [*path, 3])["route_valid"]


def test_shortest_action_set_preserves_routes_and_rejects_stale_witnesses():
    open_world = World(((0, 1, False), (0, 2, False), (1, 3, False), (2, 3, False)), (), (1, 2), 3, 0)
    native = NativeCourier()
    graph, distances = graph_and_distances(open_world, native.checked_successors)
    assert shortest_actions(open_world.initial, graph, distances) == (1, 2)
    assert shortest_actions(State(3, False, 2), graph, distances) == (STOP,)
    left, right = [1, COLLECT, 3, DELIVER], [2, COLLECT, 3, DELIVER]
    assert native.verify_plan(open_world, left)["delivered"] and native.verify_plan(open_world, right)["delivered"]

    edited_world = World(((0, 1, False), (0, 2, True), (1, 3, False), (2, 3, False)), (), (1, 2), 3, 0)
    assert not native.verify_plan(edited_world, right)["route_valid"]
    assert native.verify_plan(edited_world, left)["delivered"]
    assert native.verify_plan(open_world, right)["delivered"]


def test_reachable_dead_end_has_no_shortest_move():
    world = World(((0, 1, False), (0, 2, False), (1, 3, False)), (), (1,), 3, 0)
    graph, distances = graph_and_distances(world, python_successors)
    assert State(2) in graph
    assert shortest_actions(State(2), graph, distances) == ()
    assert shortest_actions(world.initial, graph, distances) == (1,)
