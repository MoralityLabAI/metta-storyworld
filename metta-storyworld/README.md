# MeTTa Storyworld

A rule-grounded storyworld framework scaffold on top of MeTTa/Hyperon.

## Goal
Use MeTTa for:
- explicit world state
- symbolic transition rules
- social norms / constitutions
- agent memory and role priors
- replayable event traces

Use Python for:
- LLM action proposals
- episode orchestration
- logging / export
- future dashboards

## Core loop
1. Load world state
2. Select acting agent
3. Build visible state for that agent
4. Propose action
5. Validate against affordances and norms
6. Apply transition rules
7. Score outcomes / violations
8. Append trace

## Future extensions
- DAS-backed large persistent worlds
- offline judges
- TRM/HRM routing over agent policies
- adapter-conditioned role policies

## Notes
This is a starter scaffold. Some exact MeTTa runtime forms may need normalization to the current Hyperon examples/version.
