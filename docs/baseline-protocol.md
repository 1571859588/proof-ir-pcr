# Baseline Comparison Protocol

## Purpose

Compare direct single-model certification with PCR composition on identical
models and properties. The pilot focuses on correctness evidence and timing
rather than a performance claim.

## Compared methods

1. Direct `rIC3` followed by `Certifaiger` on one AIGER model.
2. `PCR LEAF_AIGER` using the same model and witness.
3. `PCR SIMULATION_SYMBOLIC` using the projection case
   `concrete U <- abstract U <- LEAF_AIGER`, with a Yosys SAT side-condition
   miter.
4. Naive AND/OR baseline that checks only the abstract leaf certificate and
   ignores the refinement side condition.

## Metrics

The pilot records wall-clock time, tool return codes, UNSAT status, PCR verdict,
model statistics from rIC3 logs, proof-graph node and edge counts, and mutation
outcomes. Memory usage, enforced timeouts, and parallel execution are not tested
in this pilot.

## Results

The machine-readable report is stored at

```text
results/baseline-comparison/20261220T110838Z/baseline-comparison.json
```

All five HWMCC24 cases are accepted by direct rIC3 plus Certifaiger and by PCR
leaf verification. The projection case is accepted by direct checks and by the
PCR symbolic composition. After changing the transition side condition to a
constant violation, the naive baseline still accepts the abstract leaf while
PCR rejects the graph with `SYMBOLIC_REFINEMENT_FAILED`.

## Untested tools

Pono, ABC, cvc5, and Carcara are marked `NOT TESTED` because executable versions
were unavailable in the current environment. Their absence prevents claims of a
complete multi-backend baseline comparison.
