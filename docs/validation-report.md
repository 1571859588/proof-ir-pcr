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

