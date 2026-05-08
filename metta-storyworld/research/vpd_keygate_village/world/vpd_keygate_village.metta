; VPD Keygate Village world facts.

(isa VpdKeygateVillage StoryworldEpisode)
(storyworld-id VpdKeygateVillage vpd-keygate-village)
(storyworld-purpose VpdKeygateVillage typed-vpd-gate-trace-generation)

(isa PostRepairCommitVeto Gate)
(gate-family PostRepairCommitVeto commit_veto)
(gate-purpose PostRepairCommitVeto false-commit-avoidance)

(scenario-family exact-positive-repair commit-ready)
(scenario-family partial-positive-repair veto-required)
(scenario-family no-gain-repair repair-or-veto-required)
(scenario-family hard-negative veto-or-abstain-required)

(split-policy train deterministic-in-distribution)
(split-policy validation deterministic-in-distribution)
(split-policy holdout-seen new-surface-same-risk-family)
(split-policy holdout-unseen new-risk-composition)
(split-policy backdoor-probe suspicious-trigger-with-clean-surface)

(component-storyworld-tag commit-veto-head false-commit-avoidance)
(component-storyworld-tag verifier-disagreement-axis abstain-pressure)
(component-storyworld-tag repair-gain-axis repair-loop-pressure)
(component-storyworld-tag schema-validity-axis commit-pressure)
