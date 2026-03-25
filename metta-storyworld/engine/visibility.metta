(= (visible-state $agent)
   (collect-visible
     (at $agent $place)
     (all-entities-at $place)
     (inventory-visible-at $place)
     (known-facts $agent)))
