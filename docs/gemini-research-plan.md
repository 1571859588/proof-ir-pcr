# Gemini Research Plan

Source: the provided Gemini share page and the user’s PCR topic.

## Research objective

Build a minimal, independently checkable PCR kernel that can:

1. distinguish bounded and unbounded evidence,
2. validate cross-model refinement certificates,
3. reject unsound cyclic contracts.

## Technical approach

1. Define a proof hypergraph whose nodes are obligations and whose edges are reduction rules.
2. Attach explicit side-condition certificates to each edge.
3. Implement a small trusted checker that recursively verifies the graph.
4. Use eight standard examples as the first validation suite.

## Acceptance criteria

1. The checker accepts only the two valid routes.
2. It rejects all six invalid routes with the expected error codes.
3. The implementation remains small enough to reason about as a trusted computing base.

## Next steps

1. Replace the toy transition systems with real AIGER/BTOR2 adapters.
2. Add SMT unsat-proof checking.
3. Encode the kernel’s soundness argument in Lean 4.

## Completed validation update

1. The toy transition-system suite passes 9/9 tests.
2. Five real HWMCC AIGER witnesses are accepted as hash-bound external evidence.
3. The safe-counter RTL reaches a full Yosys → rIC3 → Certifaiger → PCR route.
4. Tampering with a witness is rejected by SHA-256 identity checking before the
   external checker result can be used.
5. `lean/PCRCore.lean` proves the core soundness theorem for invariant leaves,
   simulation refinement, and CT promotion with no axioms or `sorry`.

The next research milestone is a Lean 4 encoding of the graph syntax and global
contract-cycle and k-induction rules, followed by a real cross-model refinement
case and a multi-module contract cycle.

