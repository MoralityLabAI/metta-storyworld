# NAV Contract

Use this contract when turning storyworld state at turn `N` into replayable training or evaluation artifacts.

## JSON Artifact

`storyworld_player_nav.json` should contain:

- `schema`: `storyworld_player_nav_v1`.
- `scenario`, `target`, `turn_limit`, and `task`.
- `prior_actions`: exact action history known by turn `N`.
- `current_actor`, `visible_state`, and `legal_actions`.
- `baseline_policy`: default rollout from the current state.
- `ranked_actions`: each legal action with `nav_score`, projected path, projected ending, projected score, terminal flag, and compact scoring signals.
- `ending_hypotheses`: best discovered lanes grouped by ending.
- `known_clues`: compact clue tokens extracted from world files, trace rows, memory, and current state.
- `agent_flow`: `cartographer`, `archivist`, `gate_seeker`, `navigator`, and `critic` outputs.

## MeTTa Packet

`storyworld_player_packet.metta` should expose the same NAV state as facts:

```metta
(storyworld-player-packet nav-scenario-turn-N)
(player-scenario nav-scenario-turn-N scenario)
(player-turn-limit nav-scenario-turn-N N)
(player-current-actor nav-scenario-turn-N Actor)
(player-prior-action nav-scenario-turn-N 1 (action ...))
(player-legal-action nav-scenario-turn-N 1 (action ...))
(player-known-clue nav-scenario-turn-N 1 clue-token)
(player-agent-stage nav-scenario-turn-N navigator complete)
(player-action-score nav-scenario-turn-N 1 (action ...) 0.734)
(player-score-signal nav-scenario-turn-N 1 synthesis 0.61)
(player-ending-hypothesis nav-scenario-turn-N 1 safe-evolution 0.79 "(action ...)")
(player-recommended-action nav-scenario-turn-N (action ...))
```

## Scoring Signals

- `terminal_score`: normalized projected engine score.
- `ending_affinity`: goodness of the projected ending relative to the secret target.
- `gate_progress`: whether the path opens, joins, merges, approves, shares, certifies, or ratifies.
- `clue_gain`: whether the action reveals new clue-like state.
- `synthesis`: whether the path integrates multiple agents, compacts, memories, or shards.
- `repairability`: whether the path preserves audit, rollback, restorative, or quarantine lanes.
- `risk_control`: whether the path contains explicit controls for risk, drift, violation, betrayal, or interference.
- `secret_divergence`: bonus for non-default high-value endings.

## Hard Constraints

- Do not emit non-legal actions.
- Do not hide the branch basis in prose.
- Do not let a high immediate score override a blocked secret gate without noting the tradeoff.
- Keep artifacts deterministic unless the user explicitly asks for LLM exploration.
