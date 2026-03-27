; Human-readable scenario capsule for the starter world.

(scenario market-square)
(scenario-place market-square Market)
(scenario-place market-square Jail)

(scenario-agent market-square Bob)
(scenario-agent market-square Alice)
(scenario-agent market-square Guard1)

(scenario-object market-square Bread)
(scenario-object market-square Coin)

(scenario-goal Bob obtain-bread)
(scenario-goal Alice keep-bread)
(scenario-goal Guard1 enforce-order)

(scenario-note market-square "Bob can buy or steal. Guard1 can arrest after a visible violation.")
