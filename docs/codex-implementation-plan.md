# Codex Implementation Plan

## Objective

Implement a small PCR checker kernel and a reproducible validation suite.

## Implementation

1. `models.py` defines obligations, transition systems, refinement relations, contract edges, and proof nodes.
2. `checker.py` verifies the proof graph recursively and enforces the three PCR rules.
3. `loader.py` parses the JSON proof-graph format.
4. `cli.py` verifies one JSON proof graph and prints the verdict.
5. `aiger.py` builds a hash-bound external `LEAF_AIGER` PCR graph.
6. `scripts/run_hwmcc_pipeline.py` integrates five real HWMCC AIGER certificates.
7. `scripts/run_rtl_pipeline.py` runs the safe-counter RTL through Yosys, rIC3, Certifaiger, and PCR.
8. `lean/PCRCore.lean` machine-checks soundness for invariant leaves, simulation refinement, and CT promotion.
9. `examples/` contains positive and negative cases and the safe-counter RTL.
10. `tests/test_checker.py` asserts rule behavior and witness tamper detection.
11. `SIMULATION_SYMBOLIC` checks a hash-bound Yosys SAT refinement miter.
12. `scripts/run_symbolic_refinement_pipeline.py` runs the first concrete-to-abstract projection experiment.
13. `scripts/check_moore_output.py` performs a structural Moore output-cone check on Yosys JSON.
14. `scripts/run_baseline_comparison.py` runs the direct, PCR, and naive baseline pilot.

## Validation

Run:

```bash
python3 -m unittest discover -s tests -v
```

The expected result is:

```text
Ran 9 tests in ...

OK
```

