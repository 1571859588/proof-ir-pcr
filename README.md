# proof-ir-pcr

A minimal, reproducible experiment for **Proof-Carrying Reduction (PCR)** over heterogeneous semantic models and cyclic module contracts.

## Quick start

```bash
PYTHONPATH=src python3 -m pcr_kernel.cli examples/case01_valid_full_route.json
make test
```

## Repository layout

```text
src/pcr_kernel/      checker kernel, JSON loader, and AIGER evidence builder
examples/            positive and negative PCR cases and the safe-counter RTL
tests/               checker and tamper-detection unit tests
scripts/             reproducible HWMCC and RTL pipeline drivers
lean/                Lean 4 core soundness encoding
benchmarks/          compact AIGER benchmark snapshot used by the pipeline
results/             compact evidence snapshots from successful runs
slides/              experiment-report presentation
artifacts/           timestamped models, certificates, PCR graphs, and logs
external/            reviewed third-party tools and benchmark repositories
docs/                research brief, implementation plan, and validation report
```

## Current scope

The kernel implements the three core PCR rules:

1. **Simulation refinement:** a concrete model may inherit safety from an abstract model only through a checked over-approximating relation.
2. **Depth promotion:** bounded BMC evidence may become unbounded only through a completeness-threshold or k-induction certificate.
3. **Causality:** cyclic contracts are accepted only when every delayed edge is Moore-output backed and every cycle has positive total delay.

The kernel also supports an external `LEAF_AIGER` evidence node. The graph binds
the original AIGER model and witness to SHA-256 identities, and verification
reruns the independently built Certifaiger checker. The kernel does not trust a
solving log or a manifest field.

## End-to-end experiments

Run the five-model HWMCC pipeline:

```bash
python3 scripts/run_hwmcc_pipeline.py
```

Run the Verilog-to-AIGER pipeline:

```bash
python3 scripts/run_rtl_pipeline.py
```

Each run creates a timestamped directory containing:

- rIC3 and Certifaiger logs,
- generated AIGER witness,
- a hash-bound PCR graph,
- an independent PCR verification log,
- a machine-readable manifest.

The pipelines require Docker images `gipsyh/ric3:1.6` and `hdlc/yosys`, plus a
local build of Certifaiger at `external/certifaiger/bin/certifaiger`.

Check the Lean 4 soundness theorem with:

```bash
make lean-check
```

The examples cover:

- valid full route,
- missing refinement,
- bounded evidence used as unbounded evidence,
- non-positive-delay cycle,
- reversed refinement direction,
- completeness-threshold bound violation,
- non-Moore delayed edge,
- valid k-induction promotion.
