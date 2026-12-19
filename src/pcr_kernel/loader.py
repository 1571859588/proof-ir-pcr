from __future__ import annotations

from typing import Any, Mapping

from pathlib import Path

from .models import AigerModel, PCRGraph, ProofNode, TransitionSystem


def graph_from_dict(
    data: Mapping[str, Any],
    base_path: Path | None = None,
) -> PCRGraph:
    if base_path is None:
        base_path = Path.cwd()
    models = {
        model_hash: (
            AigerModel.from_dict(model_data, base_path)
            if model_data.get("format") == "aiger"
            else TransitionSystem.from_dict(model_data)
        )
        for model_hash, model_data in data.get("models", {}).items()
    }
    nodes = {
        node_id: ProofNode.from_dict(node_data, base_path)
        for node_id, node_data in data.get("nodes", {}).items()
    }
    root = data["root"]
    if root not in nodes:
        raise ValueError("root node is missing")
    return PCRGraph(models=models, nodes=nodes, root=root)
