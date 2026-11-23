; Load after evidence_proofs.metta. Sets are unordered and may be emitted twice.
; An alternative is corroborating if the two proof sets share no source root.

(= (EvidenceRoots (Evidence $record $root)) ($root))
(= (EvidenceRoots (Because $rule $proof)) (EvidenceRoots $proof))
(= (EvidenceRoots (Because $rule $left $right))
   (let* (($left-roots (EvidenceRoots $left)) ($right-roots (EvidenceRoots $right))
          ($joined (union-atom $left-roots $right-roots)))
         (unique-atom $joined)))

(= (StrictRootSubsets $candidate $sets)
   (let* (($other (superpose $sets))
          ($other-only (subtraction-atom $other $candidate))
          ($candidate-only (subtraction-atom $candidate $other)))
         (if (and (== $other-only ()) (not (== $candidate-only ()))) $other (empty))))

(= (MinimalEvidenceRoots $observer $claim $fuel)
   (let* (($sets (collapse (let $proof (Support $observer $claim $fuel) (EvidenceRoots $proof))))
          ($roots (superpose $sets))
          ($smaller (collapse (StrictRootSubsets $roots $sets))))
         (if (== $smaller ()) $roots (empty))))

(= (DisjointEvidenceRoots $observer $claim $fuel)
   (let* (($sets (collapse (MinimalEvidenceRoots $observer $claim $fuel)))
          ($left (superpose $sets))
          ($right (superpose $sets))
          ($shared (intersection-atom $left $right)))
         (if (== $shared ()) (DisjointProofs $left $right) (empty))))
