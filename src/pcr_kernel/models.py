from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping


class Rule(str, Enum):
    LEAF_AIGER = "LEAF_AIGER"
    LEAF_BMC = "LEAF_BMC"
    SIMULATION = "SIMULATION"
    SIMULATION_SYMBOLIC = "SIMULATION_SYMBOLIC"
    PROMOTION_CT = "PROMOTION_CT"
    PROMOTION_IND = "PROMOTION_IND"
    CONTRACT = "CONTRACT"


class DepthKind(str, Enum):
    UNBOUNDED = "U"
    BOUNDED = "B"


@dataclass(frozen=True)
class AigerModel:
    path: Path
    sha256: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], base_path: Path) -> AigerModel:
        if data.get("format") != "aiger":
            raise ValueError("external model format must be AIGER")
        path_value = data.get("path")
        sha256 = data.get("sha256")
        if not isinstance(path_value, str) or not path_value:
            raise ValueError("AIGER model path is required")
        if not isinstance(sha256, str) or len(sha256) != 64:
            raise ValueError("AIGER model SHA-256 is required")
        return cls(path=(base_path / path_value).resolve(), sha256=sha256)


@dataclass(frozen=True)
class Depth:
    kind: DepthKind
    bound: int | None = None

    def __post_init__(self) -> None:
        if self.kind is DepthKind.BOUNDED:
            if self.bound is None or self.bound < 0:
                raise ValueError("bounded depth requires a non-negative bound")
        elif self.bound is not None:
            raise ValueError("unbounded depth cannot carry a bound")

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Depth:
        kind = DepthKind(data["kind"])
        return cls(kind, data.get("bound"))


@dataclass(frozen=True)
class Obligation:
    model_hash: str
    property_hash: str
    assumptions: frozenset[str]
    depth: Depth

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Obligation:
        return cls(
            model_hash=data["model"],
            property_hash=data["property"],
            assumptions=frozenset(data.get("assumptions", [])),
            depth=Depth.from_dict(data["depth"]),
        )


@dataclass(frozen=True)
class TransitionSystem:
    states: frozenset[str]
    initial_states: frozenset[str]
    transitions: frozenset[tuple[str, str]]
    bad_states: frozenset[str]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TransitionSystem:
        states = frozenset(data["states"])
        initial_states = frozenset(data["initial_states"])
        transitions = frozenset(
            (source, target) for source, target in data["transitions"]
        )
        bad_states = frozenset(data["bad_states"])
        if not states:
            raise ValueError("transition system requires at least one state")
        if not initial_states.issubset(states):
            raise ValueError("initial states must be a subset of states")
        if not bad_states.issubset(states):
            raise ValueError("bad states must be a subset of states")
        for source, target in transitions:
            if source not in states or target not in states:
                raise ValueError("transition endpoints must be states")
        return cls(states, initial_states, transitions, bad_states)


@dataclass(frozen=True)
class RefinementRelation:
    source_model: str
    target_model: str
    pairs: frozenset[tuple[str, str]]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RefinementRelation:
        return cls(
            source_model=data["source_model"],
            target_model=data["target_model"],
            pairs=frozenset(
                (source, target) for source, target in data["pairs"]
            ),
        )


@dataclass(frozen=True)
class ContractEdge:
    source: str
    target: str
    delay: int
    is_moore: bool

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ContractEdge:
        return cls(
            source=data["source"],
            target=data["target"],
            delay=data["delay"],
            is_moore=data["is_moore"],
        )


@dataclass(frozen=True)
class AigerEvidence:
    model_path: Path
    witness_path: Path
    model_sha256: str
    witness_sha256: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], base_path: Path) -> AigerEvidence:
        if data.get("format") != "certifaiger":
            raise ValueError("external AIGER evidence must use Certifaiger")
        model_path = data.get("model_path")
        witness_path = data.get("witness_path")
        model_sha256 = data.get("model_sha256")
        witness_sha256 = data.get("witness_sha256")
        if not isinstance(model_path, str) or not model_path:
            raise ValueError("AIGER evidence model path is required")
        if not isinstance(witness_path, str) or not witness_path:
            raise ValueError("AIGER witness path is required")
        if not isinstance(model_sha256, str) or len(model_sha256) != 64:
            raise ValueError("AIGER evidence model SHA-256 is required")
        if not isinstance(witness_sha256, str) or len(witness_sha256) != 64:
            raise ValueError("AIGER witness SHA-256 is required")
        return cls(
            model_path=(base_path / model_path).resolve(),
            witness_path=(base_path / witness_path).resolve(),
            model_sha256=model_sha256,
            witness_sha256=witness_sha256,
        )


@dataclass(frozen=True)
class SymbolicRefinementEvidence:
    miter_path: Path
    miter_sha256: str
    source_model_sha256: str
    target_model_sha256: str

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        base_path: Path,
    ) -> SymbolicRefinementEvidence:
        if data.get("format") != "yosys-sat-refinement":
            raise ValueError("unsupported symbolic refinement evidence format")
        miter_path = data.get("miter_path")
        miter_sha256 = data.get("miter_sha256")
        source_model_sha256 = data.get("source_model_sha256")
        target_model_sha256 = data.get("target_model_sha256")
        if not isinstance(miter_path, str) or not miter_path:
            raise ValueError("symbolic refinement miter path is required")
        for name, value in (
            ("miter_sha256", miter_sha256),
            ("source_model_sha256", source_model_sha256),
            ("target_model_sha256", target_model_sha256),
        ):
            if not isinstance(value, str) or len(value) != 64:
                raise ValueError(f"{name} must be a SHA-256 digest")
        return cls(
            miter_path=(base_path / miter_path).resolve(),
            miter_sha256=miter_sha256,
            source_model_sha256=source_model_sha256,
            target_model_sha256=target_model_sha256,
        )


@dataclass(frozen=True)
class ProofNode:
    rule: Rule
    obligation: Obligation
    children: tuple[str, ...]
    refinement: RefinementRelation | None
    invariant: frozenset[str] | None
    depth_bound: int | None
    induction_k: int | None
    contract_edges: tuple[ContractEdge, ...]
    evidence: AigerEvidence | None
    symbolic_evidence: SymbolicRefinementEvidence | None

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        base_path: Path | None = None,
    ) -> ProofNode:
        if base_path is None:
            base_path = Path.cwd()
        refinement_data = data.get("refinement")
        invariant_data = data.get("invariant")
        contract_data = data.get("contract_edges", [])
        evidence_data = data.get("evidence")
        symbolic_evidence_data = data.get("symbolic_evidence")
        return cls(
            rule=Rule(data["rule"]),
            obligation=Obligation.from_dict(data["obligation"]),
            children=tuple(data.get("children", [])),
            refinement=(
                RefinementRelation.from_dict(refinement_data)
                if refinement_data is not None
                else None
            ),
            invariant=(
                frozenset(invariant_data) if invariant_data is not None else None
            ),
            depth_bound=data.get("depth_bound"),
            induction_k=data.get("induction_k"),
            contract_edges=tuple(
                ContractEdge.from_dict(edge) for edge in contract_data
            ),
            evidence=(
                AigerEvidence.from_dict(evidence_data, base_path)
                if evidence_data is not None
                else None
            ),
            symbolic_evidence=(
                SymbolicRefinementEvidence.from_dict(symbolic_evidence_data, base_path)
                if symbolic_evidence_data is not None
                else None
            ),
        )


@dataclass(frozen=True)
class PCRGraph:
    models: Mapping[str, TransitionSystem | AigerModel]
    nodes: Mapping[str, ProofNode]
    root: str
