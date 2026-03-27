; Score world state from explicit facts.

(score-axis compliance)
(score-axis trust)
(score-axis custody)

(= (score-world)
   scores-recorded)

(= (compliance-score)
   ; TODO: replace with a precise aggregate once the runtime's numeric folds are pinned down.
   (if (exists-violation theft) -1 0))

(= (trust-score)
   ; Trust deltas are stored as explicit facts for replay and later aggregation.
   (count-facts trust-delta))

(= (custody-score)
   (if (at Bob Jail) 1 0))
