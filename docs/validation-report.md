# Validation Report

Unit-test command:

```bash
python3 -m unittest discover -s tests -v
```

Result:

```text
Ran 9 tests

OK
```

| Case | Expected result | Actual result |
|---|---|---|
| `case01_valid_full_route` | accepted | accepted |
| `case02_missing_refinement` | `MISSING_SIDE_CONDITION` | `MISSING_SIDE_CONDITION` |
| `case03_bmc_as_unbounded` | `DEPTH_TYPE_VIOLATION` | `DEPTH_TYPE_VIOLATION` |
| `case04_nonpositive_cycle` | `CAUSALITY_CYCLE` | `CAUSALITY_CYCLE` |
| `case05_refinement_direction` | `REFINEMENT_DIRECTION` | `REFINEMENT_DIRECTION` |
| `case06_ct_bound` | `CT_BOUND` | `CT_BOUND` |
| `case07_non_moore_edge` | `CAUSALITY_MOORE` | `CAUSALITY_MOORE` |
| `case08_valid_k_induction` | accepted | accepted |

| `external AIGER evidence` | accepted, then rejected after witness tampering | accepted, then `EVIDENCE_HASH_MISMATCH` |

The current kernel therefore passes **9/9** unit tests.

## External AIGER integration

### HWMCC pipeline

Command:

```bash
python3 scripts/run_hwmcc_pipeline.py
```

Latest successful manifest:

```text
artifacts/hwmcc-pipeline/20261219T041245Z/manifest.json
```

Result: **5/5 PASS**. For every model, rIC3 returned `UNSAT`, Certifaiger
returned `0`, and the PCR kernel accepted the hash-bound `LEAF_AIGER` graph.

### RTL pipeline

Command:

```bash
python3 scripts/run_rtl_pipeline.py
```

Latest successful manifest:

```text
artifacts/rtl-pipeline/20261219T041255Z/manifest.json
```

Result: **PASS**. The route is:

```text
examples/rtl/simple_safe_counter.v
  -> Yosys AIGER
  -> rIC3 witness
  -> Certifaiger
  -> PCR LEAF_AIGER graph
  -> PCR kernel acceptance
```

The RTL uses a synchronous reset and a defined initial state. Yosys legalizes
the synchronized reset into plain DFF plus combinational logic before
`aigmap`, preserving the intended semantics without an async-to-sync
approximation.

## Lean 4 soundness

Command:

```bash
make lean-check
```

Container image:

```text
leanprovercommunity/lean:latest
```

Lean version:

```text
Lean (version 4.10.0, x86_64-unknown-linux-gnu, commit c375e19f6b65, Release)
```

Result: `lean/PCRCore.lean` compiles successfully and prints:

```text
'PCR.PCRProof.safe' does not depend on any axioms
```

The current Lean encoding covers:

1. inductive-invariant leaf soundness,
2. cross-state-space simulation refinement,
3. bounded-to-unbounded promotion through a completeness threshold.

Contract-cycle soundness and k-induction are not yet encoded in Lean.

## Symbolic refinement experiment

Command:

```bash
make symbolic-check
```

Latest successful manifest:

```text
artifacts/symbolic-refinement/20261220T104142Z/manifest.json
```

Result: **PASS**. The experiment performs the following route:

```text
pcr_projection_concrete.v
  -> concrete AIGER
pcr_projection_abstract.v
  -> abstract AIGER
  -> rIC3 UNSAT
  -> Certifaiger
  -> Yosys SAT side-condition miter
  -> SIMULATION_SYMBOLIC
  -> PCR ACCEPT
```

The side-condition miter proves `init_violation = 0`, `step_violation = 0`,
`bad_violation = 0`, and their disjunction. The abstraction removes the
irrelevant `payload` register and uses the counter-state projection as the
relation. The miter and both AIGER models are SHA-256 bound in the PCR graph.

This is a focused P0 experiment. The miter is currently authored for this
projection case and checked by Yosys SAT. Generic abstraction synthesis,
Carcara/cake_lpr proof replay, and large-state symbolic refinement remain open.

Gemini's second read-only audit classifies this as a real feasibility study for
`SIMULATION_SYMBOLIC`. It confirms the three side conditions and recommends
describing the miter as hand-authored for this projection case. The result does
not support a claim of generic abstraction synthesis or standalone replay of a
refinement proof object.

The negative mutation test changes `step_violation` to a constant one. Yosys
returns a nonzero status and reports a failed proof, so the mutated side
condition is rejected.

## Moore output structural check

Command:

```bash
make moore-check
```

Result: **PASS** for `pcr_projection_abstract.bad`. The checker reports that
the output cone is state-derived. A negative RTL example,
`examples/rtl/pcr_non_moore_output.v`, is rejected because the output cone
reaches a primary input.

This check is a structural prototype. It does not yet prove arbitrary
multi-module contract semantics or clock-domain properties.

## Baseline comparison pilot

Command:

```bash
make baseline-check
```

Report:

```text
results/baseline-comparison/20261220T110838Z/baseline-comparison.json
```

The same-model pilot compares direct rIC3 plus Certifaiger, PCR
`LEAF_AIGER`, PCR symbolic composition, and a naive leaf-only baseline. All
five HWMCC24 cases pass direct certification and PCR leaf verification. The
projection case passes direct checks and the composed PCR route.

The adversarial mutation changes the refinement transition condition to a
constant violation. The naive baseline accepts because it only checks the
abstract leaf. PCR rejects with `SYMBOLIC_REFINEMENT_FAILED`. This supports the
security value of checking reduction side conditions, while the pilot does not
support a performance or scalability claim.

Pono, ABC, cvc5, and Carcara are explicitly marked `NOT TESTED` in the report
because they were unavailable in the current environment. Memory usage and
enforced resource limits are also `NOT TESTED`.

