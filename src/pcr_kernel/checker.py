from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from os import environ
from pathlib import Path
import subprocess
import sys
from typing import Mapping

from .models import (
    AigerEvidence,
    AigerModel,
    ContractEdge,
    Depth,
    DepthKind,
    Obligation,
    PCRGraph,
    ProofNode,
    RefinementRelation,
    Rule,
    SymbolicRefinementEvidence,
    TransitionSystem,
)


DEFAULT_CERTIFAIGER = (
    Path(__file__).resolve().parents[2] / "external/certifaiger/bin/certifaiger"
)
DEFAULT_SYMBOLIC_CHECKER = (
    Path(__file__).resolve().parents[2] / "scripts/check_symbolic_refinement.py"
)
AIGER_BAD_PROPERTY = "aiger:bad"


class PCRVerificationError(Exception):
    def __init__(self, code: str, reason: str) -> None:
        super().__init__(reason)
        self.code = code
        self.reason = reason


@dataclass(frozen=True)
class Verdict:
    accepted: bool
    error_code: str | None
    reason: str
    log: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "accepted": self.accepted,
            "error_code": self.error_code,
            "reason": self.reason,
            "log": list(self.log),
        }


def verify_graph(graph: PCRGraph) -> Verdict:
    log: list[str] = []
    try:
        _verify_node(graph.root, graph, set(), log)
        return Verdict(True, None, "valid", tuple(log))
    except PCRVerificationError as error:
        return Verdict(False, error.code, error.reason, tuple(log))


def _verify_node(
    node_id: str,
    graph: PCRGraph,
    stack: set[str],
    log: list[str],
) -> None:
    if node_id in stack:
        raise PCRVerificationError("CYCLICAL_PROOF", f"proof node {node_id} is cyclic")
    if node_id not in graph.nodes:
        raise PCRVerificationError("MISSING_NODE", f"proof node {node_id} is missing")
    node = graph.nodes[node_id]
    if node.obligation.model_hash not in graph.models:
        raise PCRVerificationError(
            "MISSING_MODEL",
            f"model {node.obligation.model_hash} is missing",
        )
    stack.add(node_id)
    log.append(f"node {node_id}: checking rule {node.rule.value}")
    for child_id in node.children:
        _verify_node(child_id, graph, stack, log)
    _check_rule(node_id, node, graph, log)
    log.append(f"node {node_id}: accepted rule {node.rule.value}")
    stack.remove(node_id)


def _check_rule(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    if node.rule is Rule.LEAF_AIGER:
        _check_leaf_aiger(node_id, node, graph, log)
    elif node.rule is Rule.LEAF_BMC:
        _check_leaf_bmc(node_id, node, graph)
    elif node.rule is Rule.SIMULATION:
        _check_simulation(node_id, node, graph)
    elif node.rule is Rule.SIMULATION_SYMBOLIC:
        _check_simulation_symbolic(node_id, node, graph, log)
    elif node.rule is Rule.PROMOTION_CT:
        _check_promotion_ct(node_id, node, graph, log)
    elif node.rule is Rule.PROMOTION_IND:
        _check_promotion_ind(node_id, node, graph, log)
    elif node.rule is Rule.CONTRACT:
        _check_contract(node_id, node)
    else:
        raise PCRVerificationError("INVALID_RULE", f"unknown rule {node.rule}")


def _check_leaf_aiger(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    if node.children:
        raise PCRVerificationError(
            "INVALID_CHILDREN", f"node {node_id}: LEAF_AIGER cannot have children"
        )
    if node.evidence is not None:
        if node.invariant is not None:
            raise PCRVerificationError(
                "AMBIGUOUS_EVIDENCE",
                f"node {node_id}: internal invariant and external AIGER evidence conflict",
            )
        _check_external_aiger_evidence(node_id, node, graph, log)
        return
    if node.invariant is None:
        raise PCRVerificationError(
            "MISSING_SIDE_CONDITION", f"node {node_id}: invariant is missing"
        )
    if node.obligation.depth.kind is not DepthKind.UNBOUNDED:
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: AIGER invariant must certify an unbounded obligation",
        )
    model = graph.models[node.obligation.model_hash]
    if not isinstance(model, TransitionSystem):
        raise PCRVerificationError(
            "MODEL_FORMAT_MISMATCH",
            f"node {node_id}: internal invariant requires an explicit transition system",
        )
    if not check_inductive_invariant(model, node.invariant):
        raise PCRVerificationError(
            "INVALID_INVARIANT",
            f"node {node_id}: invariant is not inductive or excludes bad states",
        )


def _check_external_aiger_evidence(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    evidence = node.evidence
    assert evidence is not None
    model = graph.models[node.obligation.model_hash]
    if not isinstance(model, AigerModel):
        raise PCRVerificationError(
            "MODEL_FORMAT_MISMATCH",
            f"node {node_id}: external AIGER evidence requires an AIGER model",
        )
    if evidence.model_path != model.path:
        raise PCRVerificationError(
            "EVIDENCE_MODEL_MISMATCH",
            f"node {node_id}: evidence model does not match the declared model",
        )
    if node.obligation.property_hash != AIGER_BAD_PROPERTY:
        raise PCRVerificationError(
            "PROPERTY_MISMATCH",
            f"node {node_id}: external AIGER evidence only certifies {AIGER_BAD_PROPERTY}",
        )
    if node.obligation.assumptions:
        raise PCRVerificationError(
            "UNSUPPORTED_ASSUMPTIONS",
            f"node {node_id}: external AIGER evidence does not support assumptions",
        )
    try:
        model_digest = _file_sha256(model.path)
        witness_digest = _file_sha256(evidence.witness_path)
    except OSError as error:
        raise PCRVerificationError(
            "MISSING_EVIDENCE_FILE",
            f"node {node_id}: cannot read external AIGER evidence: {error}",
        ) from error
    if model_digest != model.sha256 or model_digest != evidence.model_sha256:
        raise PCRVerificationError(
            "EVIDENCE_HASH_MISMATCH",
            f"node {node_id}: AIGER model hash does not match its declared identity",
        )
    if witness_digest != evidence.witness_sha256:
        raise PCRVerificationError(
            "EVIDENCE_HASH_MISMATCH",
            f"node {node_id}: AIGER witness hash does not match its declared identity",
        )
    checker_path = Path(environ.get("PCR_CERTIFAIGER", str(DEFAULT_CERTIFAIGER)))
    if not checker_path.is_file() or not checker_path.stat().st_mode & 0o111:
        raise PCRVerificationError(
            "MISSING_EXTERNAL_CHECKER",
            f"node {node_id}: executable Certifaiger checker is unavailable",
        )
    log.append(
        f"node {node_id}: checking external AIGER evidence with {checker_path}"
    )
    result = subprocess.run(
        [str(checker_path), str(model.path), str(evidence.witness_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    log.append(
        f"node {node_id}: Certifaiger returned {result.returncode}"
    )
    if result.stdout.strip():
        log.append(f"node {node_id}: Certifaiger output: {result.stdout.strip()}")
    if result.returncode != 0:
        raise PCRVerificationError(
            "EXTERNAL_CHECKER_FAILED",
            f"node {node_id}: Certifaiger rejected the AIGER witness",
        )


def _file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_leaf_bmc(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
) -> None:
    if node.children:
        raise PCRVerificationError(
            "INVALID_CHILDREN", f"node {node_id}: LEAF_BMC cannot have children"
        )
    if node.depth_bound is None:
        raise PCRVerificationError(
            "MISSING_SIDE_CONDITION", f"node {node_id}: BMC depth is missing"
        )
    if node.obligation.depth.kind is not DepthKind.BOUNDED:
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: BMC evidence cannot certify an unbounded obligation",
        )
    if node.obligation.depth.bound != node.depth_bound:
        raise PCRVerificationError(
            "DEPTH_MISMATCH",
            f"node {node_id}: obligation depth and BMC depth differ",
        )
    model = graph.models[node.obligation.model_hash]
    if not check_bmc(model, node.depth_bound):
        raise PCRVerificationError(
            "BMC_COUNTEREXAMPLE",
            f"node {node_id}: bad state is reachable within {node.depth_bound} steps",
        )


def _check_simulation(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
) -> None:
    if len(node.children) != 1:
        raise PCRVerificationError(
            "INVALID_CHILDREN", f"node {node_id}: SIMULATION requires one child"
        )
    if node.refinement is None:
        raise PCRVerificationError(
            "MISSING_SIDE_CONDITION",
            f"node {node_id}: refinement relation is missing",
        )
    child_id = node.children[0]
    child = graph.nodes[child_id]
    if node.refinement.source_model != node.obligation.model_hash:
        raise PCRVerificationError(
            "REFINEMENT_DIRECTION",
            f"node {node_id}: refinement source model does not match parent model",
        )
    if node.refinement.target_model != child.obligation.model_hash:
        raise PCRVerificationError(
            "REFINEMENT_DIRECTION",
            f"node {node_id}: refinement target model does not match child model",
        )
    if node.obligation.property_hash != child.obligation.property_hash:
        raise PCRVerificationError(
            "PROPERTY_MISMATCH",
            f"node {node_id}: parent and child properties differ",
        )
    if node.obligation.assumptions != child.obligation.assumptions:
        raise PCRVerificationError(
            "ASSUMPTION_MISMATCH",
            f"node {node_id}: parent and child assumptions differ",
        )
    if not depth_implies(child.obligation.depth, node.obligation.depth):
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: child depth does not imply parent depth",
        )
    source = graph.models[node.refinement.source_model]
    target = graph.models[node.refinement.target_model]
    if not check_refinement(source, target, node.refinement):
        raise PCRVerificationError(
            "INVALID_REFINEMENT",
            f"node {node_id}: refinement relation is not a sound simulation",
        )


def _check_simulation_symbolic(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    if len(node.children) != 1:
        raise PCRVerificationError(
            "INVALID_CHILDREN",
            f"node {node_id}: SIMULATION_SYMBOLIC requires one child",
        )
    if node.refinement is None or node.symbolic_evidence is None:
        raise PCRVerificationError(
            "MISSING_SIDE_CONDITION",
            f"node {node_id}: symbolic refinement evidence is missing",
        )
    child = graph.nodes[node.children[0]]
    source = graph.models.get(node.obligation.model_hash)
    target = graph.models.get(child.obligation.model_hash)
    if not isinstance(source, AigerModel) or not isinstance(target, AigerModel):
        raise PCRVerificationError(
            "MODEL_FORMAT_MISMATCH",
            f"node {node_id}: symbolic refinement requires AIGER source and target models",
        )
    if node.refinement.source_model != node.obligation.model_hash:
        raise PCRVerificationError(
            "REFINEMENT_DIRECTION",
            f"node {node_id}: symbolic source model does not match parent model",
        )
    if node.refinement.target_model != child.obligation.model_hash:
        raise PCRVerificationError(
            "REFINEMENT_DIRECTION",
            f"node {node_id}: symbolic target model does not match child model",
        )
    if node.obligation.property_hash != child.obligation.property_hash:
        raise PCRVerificationError(
            "PROPERTY_MISMATCH",
            f"node {node_id}: parent and child properties differ",
        )
    if node.obligation.assumptions != child.obligation.assumptions:
        raise PCRVerificationError(
            "ASSUMPTION_MISMATCH",
            f"node {node_id}: parent and child assumptions differ",
        )
    if not depth_implies(child.obligation.depth, node.obligation.depth):
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: child depth does not imply parent depth",
        )
    evidence = node.symbolic_evidence
    if evidence.source_model_sha256 != source.sha256:
        raise PCRVerificationError(
            "EVIDENCE_HASH_MISMATCH",
            f"node {node_id}: symbolic source model identity differs",
        )
    if evidence.target_model_sha256 != target.sha256:
        raise PCRVerificationError(
            "EVIDENCE_HASH_MISMATCH",
            f"node {node_id}: symbolic target model identity differs",
        )
    try:
        miter_digest = _file_sha256(evidence.miter_path)
    except OSError as error:
        raise PCRVerificationError(
            "MISSING_EVIDENCE_FILE",
            f"node {node_id}: cannot read symbolic refinement miter: {error}",
        ) from error
    if miter_digest != evidence.miter_sha256:
        raise PCRVerificationError(
            "EVIDENCE_HASH_MISMATCH",
            f"node {node_id}: symbolic refinement miter hash differs",
        )
    if not DEFAULT_SYMBOLIC_CHECKER.is_file():
        raise PCRVerificationError(
            "MISSING_EXTERNAL_CHECKER",
            f"node {node_id}: symbolic refinement checker is unavailable",
        )
    log.append(
        f"node {node_id}: checking symbolic refinement with {DEFAULT_SYMBOLIC_CHECKER}"
    )
    result = subprocess.run(
        [
            str(Path(sys.executable)),
            str(DEFAULT_SYMBOLIC_CHECKER),
            str(evidence.miter_path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    if result.stdout.strip():
        log.append(f"node {node_id}: symbolic checker output: {result.stdout.strip()}")
    if result.returncode != 0 or "PCR_SYMBOLIC_REFINEMENT_PASS" not in result.stdout:
        raise PCRVerificationError(
            "SYMBOLIC_REFINEMENT_FAILED",
            f"node {node_id}: symbolic refinement side-condition failed",
        )


def _check_promotion_ct(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    if len(node.children) != 1:
        raise PCRVerificationError(
            "INVALID_CHILDREN", f"node {node_id}: PROMOTION_CT requires one child"
        )
    child_id = node.children[0]
    child = graph.nodes[child_id]
    if child.obligation.depth.kind is not DepthKind.BOUNDED:
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: PROMOTION_CT requires a bounded child",
        )
    if not same_target(node.obligation, child.obligation):
        raise PCRVerificationError(
            "TARGET_MISMATCH",
            f"node {node_id}: promotion target differs from child obligation",
        )
    model = graph.models[child.obligation.model_hash]
    diameter = compute_diameter(model)
    log.append(f"node {node_id}: computed diameter {diameter}")
    if child.obligation.depth.bound is None or child.obligation.depth.bound < diameter:
        raise PCRVerificationError(
            "CT_BOUND",
            f"node {node_id}: BMC depth is smaller than the completeness threshold",
        )


def _check_promotion_ind(
    node_id: str,
    node: ProofNode,
    graph: PCRGraph,
    log: list[str],
) -> None:
    if len(node.children) != 1:
        raise PCRVerificationError(
            "INVALID_CHILDREN", f"node {node_id}: PROMOTION_IND requires one child"
        )
    if node.induction_k is None or node.induction_k < 1:
        raise PCRVerificationError(
            "INVALID_INDUCTION",
            f"node {node_id}: k-induction requires k >= 1",
        )
    child_id = node.children[0]
    child = graph.nodes[child_id]
    if child.obligation.depth.kind is not DepthKind.BOUNDED:
        raise PCRVerificationError(
            "DEPTH_TYPE_VIOLATION",
            f"node {node_id}: PROMOTION_IND requires a bounded child",
        )
    if not same_target(node.obligation, child.obligation):
        raise PCRVerificationError(
            "TARGET_MISMATCH",
            f"node {node_id}: promotion target differs from child obligation",
        )
    if child.obligation.depth.bound is None or child.obligation.depth.bound < node.induction_k:
        raise PCRVerificationError(
            "INDUCTION_BASE",
            f"node {node_id}: BMC base depth is smaller than k",
        )
    model = graph.models[child.obligation.model_hash]
    if not check_k_induction(model, node.induction_k):
        raise PCRVerificationError(
            "INDUCTION_STEP",
            f"node {node_id}: {node.induction_k}-induction step fails",
        )
    log.append(f"node {node_id}: verified {node.induction_k}-induction step")


def _check_contract(node_id: str, node: ProofNode) -> None:
    if not node.contract_edges:
        raise PCRVerificationError(
            "MISSING_SIDE_CONDITION",
            f"node {node_id}: contract graph is empty",
        )
    for edge in node.contract_edges:
        if edge.delay < 0:
            raise PCRVerificationError(
                "INVALID_DELAY",
                f"node {node_id}: edge {edge.source}->{edge.target} has negative delay",
            )
        if edge.delay > 0 and not edge.is_moore:
            raise PCRVerificationError(
                "CAUSALITY_MOORE",
                f"node {node_id}: delayed edge {edge.source}->{edge.target} is not Moore",
            )
    if has_zero_delay_cycle(node.contract_edges):
        raise PCRVerificationError(
            "CAUSALITY_CYCLE",
            f"node {node_id}: zero-delay cycle breaks strict causality",
        )


def check_inductive_invariant(
    system: TransitionSystem,
    invariant: frozenset[str],
) -> bool:
    if not system.initial_states.issubset(invariant):
        return False
    if invariant & system.bad_states:
        return False
    for source, target in system.transitions:
        if source in invariant and target not in invariant:
            return False
    return True


def check_bmc(system: TransitionSystem, bound: int) -> bool:
    frontier = set(system.initial_states)
    seen = set(frontier)
    for _ in range(bound + 1):
        if frontier & system.bad_states:
            return False
        successors = {
            target
            for source, target in system.transitions
            if source in frontier
        }
        frontier = successors - seen
        seen.update(frontier)
    return True


def check_refinement(
    source_system: TransitionSystem,
    target_system: TransitionSystem,
    relation: RefinementRelation,
) -> bool:
    source_map: dict[str, set[str]] = {}
    for source, target in relation.pairs:
        if source not in source_system.states or target not in target_system.states:
            return False
        source_map.setdefault(source, set()).add(target)
    if any(state not in source_map for state in source_system.states):
        return False
    for source in source_system.initial_states:
        if not source_map[source] & target_system.initial_states:
            return False
    for source_state, related_states in source_map.items():
        for source_target in _successors(source_system, source_state):
            for abstract_state in related_states:
                if not any(
                    abstract_target in related_states
                    for abstract_target in _successors(target_system, abstract_state)
                    if (source_target, abstract_target) in relation.pairs
                ):
                    return False
    for source_state, abstract_states in source_map.items():
        if source_state in source_system.bad_states:
            if not abstract_states.issubset(target_system.bad_states):
                return False
    return True


def compute_diameter(system: TransitionSystem) -> int:
    queue = list(system.initial_states)
    distances = {state: 0 for state in system.initial_states}
    while queue:
        state = queue.pop(0)
        for target in _successors(system, state):
            if target not in distances:
                distances[target] = distances[state] + 1
                queue.append(target)
    return max(distances.values(), default=0)


def check_k_induction(system: TransitionSystem, k: int) -> bool:
    if k < 1:
        return False
    for start in system.states:
        if start in system.bad_states:
            continue
        stack: list[tuple[str, tuple[str, ...]]] = [(start, (start,))]
        while stack:
            state, path = stack.pop()
            if len(path) == k:
                if any(
                    target in system.bad_states
                    for target in _successors(system, state)
                ):
                    return False
            else:
                for target in _successors(system, state):
                    if target not in system.bad_states:
                        stack.append((target, path + (target,)))
    return True


def has_zero_delay_cycle(edges: tuple[ContractEdge, ...]) -> bool:
    graph: dict[str, list[str]] = {}
    for edge in edges:
        if edge.delay == 0:
            graph.setdefault(edge.source, []).append(edge.target)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for target in graph.get(node, []):
            if visit(target):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in list(graph))


def depth_implies(child: Depth, parent: Depth) -> bool:
    if parent.kind is DepthKind.UNBOUNDED:
        return child.kind is DepthKind.UNBOUNDED
    if child.kind is DepthKind.UNBOUNDED:
        return True
    assert child.bound is not None
    assert parent.bound is not None
    return child.bound >= parent.bound


def same_target(first: Obligation, second: Obligation) -> bool:
    return (
        first.model_hash == second.model_hash
        and first.property_hash == second.property_hash
        and first.assumptions == second.assumptions
    )


def _successors(system: TransitionSystem, state: str) -> set[str]:
    return {
        target for source, target in system.transitions if source == state
    }
