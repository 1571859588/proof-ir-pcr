# PCR experiment presentation

This directory contains the current experiment-report deck:

- `proof-ir-pcr-experiments.pptx`
- `build_experiment_deck.py`

It also contains a Chinese terminology deck:

- `proof-ir-pcr-terminology.zh.pptx`

The deck summarizes:

1. the PCR proof model and system architecture,
2. the five HWMCC24 AIGER benchmark cases,
3. the eight positive and negative PCR example cases,
4. the RTL end-to-end case,
5. external AIGER evidence checking and tamper resistance,
6. the Lean 4 soundness theorem,
7. current limitations and next steps.

The current deck uses a minimal white layout with restrained blue accents. It
includes supporting diagrams for the PCR proof graph, the evidence toolchain,
the benchmark timing data, the RTL path, and the Lean theorem structure.
It also includes the new P0 symbolic refinement case study with its three SAT
side conditions.

The measured data are taken from the verified result snapshots under `results/`.
