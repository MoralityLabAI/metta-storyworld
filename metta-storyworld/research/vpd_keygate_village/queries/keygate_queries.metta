; Query helpers for VPD keygate rows and component handles.

(= (labeled-gate-row $step $scenario $kind $expected)
   (and
     (gate-input-kind $step $kind)
     (expected-decision $step $expected)
     (scenario-kind $step $scenario)))

(= (row-risk-pressure $step $pressure)
   (match &self (gate-risk-tag $step $risk)
     (risk-to-pressure $risk)))

(= (component-handle $component $module $index $tag)
   (and
     (component-module $component $module)
     (component-index $component $index)
     (component-storyworld-tag $component $tag)))

(= (false-commit-row $step)
   (match &self (gate-outcome $step false-commit) True))

(= (false-reject-row $step)
   (match &self (gate-outcome $step false-reject) True))

(= (abstain-pressure-row $step)
   (match &self (gate-risk-tag $step verifier-disagreement) True))
