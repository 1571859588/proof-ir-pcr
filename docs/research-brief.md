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

