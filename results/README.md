# Result snapshots

This directory contains compact, replayable evidence from the latest successful
runs:

- rIC3 logs,
- Certifaiger logs,
- generated AIGER witnesses,
- hash-bound PCR graphs,
- PCR verification logs,
- machine-readable manifests.

The symbolic refinement snapshot is under `symbolic-refinement/`. Its negative
mutation log records a failed Yosys proof after the transition side condition
was deliberately corrupted.

The baseline comparison report is under `baseline-comparison/`.

The `artifacts/` directory remains a local, timestamped output area and is not
tracked by Git. Re-run the pipeline scripts to regenerate equivalent results.
