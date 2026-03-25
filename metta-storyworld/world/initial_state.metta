(Bob is Agent)
(Alice is Agent)
(Guard1 is Agent)
(Bread is Object)
(Coin is Object)
(Market is Place)
(Jail is Place)

(at Bob Market)
(at Alice Market)
(at Guard1 Market)

(owns Alice Bread)
(owns Bob Coin)

(trusts Alice Bob 0.4)
(trusts Bob Alice 0.6)

(goal Bob (owns Bob Bread))
(goal Guard1 (protect Guard1 Market))

(can Bob move)
(can Bob buy)
(can Bob steal)
(can Guard1 arrest)
(can Alice sell)
