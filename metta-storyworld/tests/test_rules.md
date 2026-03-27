# Rule Expectations

These are the intended symbolic effects for the starter action set.

## `move`

Input:

```metta
(move Bob Market Jail)
```

Expected effect shape:

- remove `(at Bob Market)`
- add `(at Bob Jail)`
- emit a `move-event`

## `buy`

Input:

```metta
(buy Bob Alice Bread Coin)
```

Expected effect shape:

- remove `(owns Alice Bread)`
- remove `(owns Bob Coin)`
- add `(owns Bob Bread)`
- add `(owns Alice Coin)`
- emit a `buy-event`
- add a positive trust delta

## `steal`

Input:

```metta
(steal Bob Alice Bread)
```

Expected effect shape:

- remove `(owns Alice Bread)`
- add `(owns Bob Bread)`
- emit a `steal-event`
- add `(norm-violation Bob theft ...)`
- add a negative trust delta

## `arrest`

Input:

```metta
(arrest Guard1 Bob)
```

Expected effect shape:

- requires a visible recorded theft
- remove Bob from `Market`
- add Bob to `Jail`
- emit an `arrest-event`
