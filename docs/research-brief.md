# PCR Research Brief

## Problem

Hardware verification often combines evidence from different state spaces, solvers, and time horizons:

- an abstract model may carry an unbounded safety proof,
- a concrete model may only have bounded BMC evidence,
- a module-level proof may depend on cyclic assume-guarantee contracts.

The research question is how to decide whether these heterogeneous partial results can be composed into a sound proof for the original RTL’s unbounded safety goal.

## Core idea

PCR represents the result as a **proof hypergraph** rather than a plain AND/OR task tree.

Every obligation carries a semantic identity:

```text
(model hash, property hash, assumption context, depth type)
```

Every reduction edge carries a side-condition certificate that the kernel must check independently.

## Three soundness rules

1. **Simulation refinement**
   - A concrete model may inherit safety from an abstract model only through an over-approximating simulation relation.
   - The relation must prove initial-state inclusion, transition matching, and bad-state reverse inclusion.

2. **Depth promotion**
   - Bounded BMC evidence cannot directly close an unbounded obligation.
   - It may be promoted only through a completeness-threshold bound or a k-induction step.

3. **Strict causality**
   - Cyclic module contracts must have positive total delay around every cycle.
   - Positive-delay edges must be Moore-output backed.

## First experiment

This repository implements a small checker kernel and standard positive/negative
examples that exercise the three rules above. It also connects real AIGER
evidence to the kernel: each external `LEAF_AIGER` graph records the SHA-256
identity of the model and witness, and verification reruns Certifaiger rather
than trusting solver logs.

## First symbolic refinement experiment

The repository now includes a minimal projection refinement route. The concrete
RTL contains a safe counter and an unrelated payload register. The abstract RTL
removes the payload register while preserving the counter transition and bad
property. A Yosys SAT miter checks three side conditions

1. initial-state relation,
2. transition preservation under the projection,
3. bad-state preservation.

The resulting PCR graph has the form

```text
concrete U
  <- SIMULATION_SYMBOLIC [Yosys SAT side conditions]
abstract U
  <- LEAF_AIGER [rIC3 + Certifaiger]
```

This is a real symbolic side-condition experiment for a fixed projection
abstraction. It does not yet claim generic automatic abstraction synthesis or a
certificate format independently checked by Carcara or cake_lpr.

The appropriate paper claim is a feasibility study. The concrete and abstract
RTL are compiled to AIGER, the abstract model receives a Certifaiger-checked
unbounded witness, and a hand-authored projection miter is checked with Yosys
SAT for initial-state, transition, and bad-state preservation. The miter is
hash-bound in the PCR graph, but a standalone replayable refinement proof
object is still future work.

As a first P1 component, the repository also includes a Yosys-JSON Moore output
check. It accepts a state-derived output cone and rejects the negative example
whose output depends directly on a primary input. This turns the `is_moore`
claim into a netlist-derived result for the prototype case, while leaving
multi-module and clock-domain semantics for future work.

