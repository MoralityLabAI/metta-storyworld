(= (apply-action (steal $thief $victim $obj))
   (do
     (remove-atom (owns $victim $obj))
     (add-atom (owns $thief $obj))
     (new-event (theft-event $thief $victim $obj))
     (add-atom (norm-violation $thief steal))
     (add-atom (trust-delta $victim $thief -0.4))))
