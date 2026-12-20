from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pcr_kernel.checker import verify_graph
from pcr_kernel.aiger import write_pcr_graph
from pcr_kernel.loader import graph_from_dict


class PCRCheckerTests(unittest.TestCase):
    def verify_example(self, name: str):
        path = ROOT / "examples" / f"{name}.json"
        with path.open(encoding="utf-8") as stream:
            graph = graph_from_dict(json.load(stream))
        return verify_graph(graph)

    def test_case01_valid_full_route_is_accepted(self):
        verdict = self.verify_example("case01_valid_full_route")
        self.assertTrue(verdict.accepted)

    def test_case02_missing_refinement_is_rejected(self):
        verdict = self.verify_example("case02_missing_refinement")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "MISSING_SIDE_CONDITION")

    def test_case03_bmc_as_unbounded_is_rejected(self):
        verdict = self.verify_example("case03_bmc_as_unbounded")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "DEPTH_TYPE_VIOLATION")

    def test_case04_nonpositive_cycle_is_rejected(self):
        verdict = self.verify_example("case04_nonpositive_cycle")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "CAUSALITY_CYCLE")

    def test_case05_refinement_direction_is_rejected(self):
        verdict = self.verify_example("case05_refinement_direction")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "REFINEMENT_DIRECTION")

    def test_case06_ct_bound_is_rejected(self):
        verdict = self.verify_example("case06_ct_bound")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "CT_BOUND")

    def test_case07_non_moore_edge_is_rejected(self):
        verdict = self.verify_example("case07_non_moore_edge")
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "CAUSALITY_MOORE")

    def test_case08_valid_k_induction_is_accepted(self):
        verdict = self.verify_example("case08_valid_k_induction")
        self.assertTrue(verdict.accepted)

    def test_external_aiger_evidence_is_hash_bound_and_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "model.aig"
            witness = root / "witness.aag"
            graph_path = root / "pcr_graph.json"
            checker = root / "checker"
            model.write_text("aig model", encoding="utf-8")
            witness.write_text("aag witness", encoding="utf-8")
            checker.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            checker.chmod(0o755)
            write_pcr_graph(model, witness, graph_path)

            with graph_path.open(encoding="utf-8") as stream:
                graph = graph_from_dict(json.load(stream), root)

            old_checker = os.environ.get("PCR_CERTIFAIGER")
            os.environ["PCR_CERTIFAIGER"] = str(checker)
            try:
                accepted = verify_graph(graph)
                witness.write_text("tampered witness", encoding="utf-8")
                rejected = verify_graph(graph)
            finally:
                if old_checker is None:
                    os.environ.pop("PCR_CERTIFAIGER", None)
                else:
                    os.environ["PCR_CERTIFAIGER"] = old_checker

        self.assertTrue(accepted.accepted)
        self.assertFalse(rejected.accepted)
        self.assertEqual(rejected.error_code, "EVIDENCE_HASH_MISMATCH")

    def test_internal_invariant_is_checked(self):
        path = ROOT / "examples" / "case01_valid_full_route.json"
        with path.open(encoding="utf-8") as stream:
            data = json.load(stream)
        data["nodes"]["abstract"]["invariant"] = ["a_err"]
        verdict = verify_graph(graph_from_dict(data))
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.error_code, "INVALID_INVARIANT")


if __name__ == "__main__":
    unittest.main()
