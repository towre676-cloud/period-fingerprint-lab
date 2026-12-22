# Compositional reconstruction 1.2

The object transported between programs is a typed finite contract: states consistent
with trusted observations, the target required downstream, and a catalogue of
positive-cost probes computed on those states. A target is recoverable precisely
when all observationally equivalent states have the same target.

## Exact guarantees

For a static set S and arbitrary channel errors e, erasures h, a uniform target
decoder exists iff every pair with distinct targets differs on more than 2e+h
chosen channels. Necessity follows by partitioning differing positions between
two error supports and a shared erasure support; both states then admit one
received word. This also obstructs adaptive procedures restricted to S, because
a fixed common received word yields the same entire adaptive transcript.

For a conditioned finite fibre, adaptive Bellman states contain the unused
catalogue, remaining erasure allowance, and disjoint layers of possible states,
one layer per consumed error count. A truthful reading keeps a state in its
layer; a wrong reading moves it one layer higher, deleting it if the error
allowance is exhausted. Erasures keep all layers and consume an erasure.
Terminality means all surviving states have the same target, not necessarily
that one state survives. Positive-cost constant probes can be discarded when
no surviving candidate and no erasure budget can permit further faults.
The complete minimax recurrence optimizes the worst-case total cost.
The verifier checks every candidate-by-candidate transition, every admissible
action, every required child, the minimizers, and rejects extra unreachable rows.
The concrete adversary checker enumerates all reachable leaves for each truth
and checks equality to its target, including attainment of the worst cost.
Out-of-alphabet scalar or grouped readings count as errors. Probe labels make
each acquisition single-use; explicit repeated labels represent new acquisitions.
Fault budget is e+h <= 2, maximum 30 conditioned states, 12 possible probes,
25,000 ambient states, and 120,000 Bellman rows. No claim beyond these bounds.

## Cross-program interfaces

* Germain–Smale/CRT: the archived interlaced polynomial x^4-4 and numerator
  x^2+2 over denominator 4. Verify factor product, ownership mod both factors,
  idempotence, unit denominator, and idempotence after modular descent.
  Compose with integral constraints on (Z/3)^4 and evaluate linear probes
  generated from the exact projected target. This models a finite reduction,
  not rational spectral reconstruction on arbitrary inputs.
* Integral extensions: use the archived Z/4 x Z/6 marked Ext fibre with trusted
  parity, and compute the middle group's Smith invariant factors from gcds of
  minors of the extension presentation. The exact observable target is coarser
  than the full marked extension class. On this fibre the coarser target costs
  2, versus 3 to recover the full class, in the same catalogue. Finite enumeration checks every class.
* Annular: take the 12 scalar character rows of the archived composite schedule,
  grouped into six channels, and condition on three trusted integral readings.
  Explicitly check every character descends to the original quotient. The
  archived row catalogue is fixed data; this code does not re-prove the
  underlying monodromy derivation, nor claim global five-channel optimality.
* Aneuralese/Vero: archived finite threshold catalogue, eleven possible cuts.
  Also test a trusted four-cut restriction: two independently acquired copies
  of each remaining threshold probe allow a single erasure.
  This is a mathematical experiment on archived predicates, not live scout behavior.

## Replay

Run `node research/compositional_reconstruction/test.mjs` from repository root.
The results file records exact outcomes from eight inputs, including obstructions.
All concrete permitted adversarial leaves are checked; nine deliberately
corrupted bridges, source witnesses or certificates are rejected.
The Lean file proves structural determination, composition, pullback,
refinement, common-word obstruction including adaptive transcript invariance,
construction of common received words under covered differences, and the
local budget inequality. The full numerical optimality calculations are
executed in the independent finite verifier and are not Lean-formalized.

This work is additive. It does not replace the existing Python kernel,
merge its pending integration PRs, or change live sites.
