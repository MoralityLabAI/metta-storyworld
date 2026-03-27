; Core ontology for a tiny symbolic storyworld.
; TODO: normalize any type declarations to the exact MeTTa runtime in use.

(: Agent Type)
(: Object Type)
(: Place Type)
(: Action Type)
(: Event Type)
(: Norm Type)

(: at (-> Atom Atom))
(: owns (-> Atom Atom))
(: connected (-> Atom Atom))
(: trusts (-> Atom Atom Number))
(: actor-role (-> Atom Atom))
(: action-type (-> Atom Atom))
(: action-actor (-> Atom Atom))
(: action-target (-> Atom Atom))
(: action-object (-> Atom Atom))
(: action-from (-> Atom Atom))
(: action-to (-> Atom Atom))
(: action-cost (-> Atom Atom))
(: event-kind (-> Atom Atom))
(: event-actor (-> Atom Atom))
(: event-target (-> Atom Atom))
(: event-object (-> Atom Atom))
(: event-place (-> Atom Atom))
(: norm-violation (-> Atom Atom Atom))
(: trust-delta (-> Atom Atom Number Atom))
(: visible-fact (-> Atom Atom))
(: step-record (-> Atom Atom))
(: score (-> Atom Number))

(isa Bob Agent)
(isa Alice Agent)
(isa Guard1 Agent)

(isa Bread Object)
(isa Coin Object)

(isa Market Place)
(isa Jail Place)

(connected Market Jail)
(connected Jail Market)

(actor-role Bob citizen)
(actor-role Alice merchant)
(actor-role Guard1 guard)
