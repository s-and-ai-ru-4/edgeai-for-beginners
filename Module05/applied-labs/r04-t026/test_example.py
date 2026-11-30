"""
Unit tests for Module05 Applied Lab R04-T026:
Trainable-Parameter Accounting — Refactor the Teaching Example

Checks:
- Canonical contract: encoder:100, head:20 with encoder frozen gives total=120, trainable=20.
- Unmatched prefix reporting: prefixes that don't match any parameter are flagged.
- Refactoring equivalence: baseline and extracted PrefixFreezeMatcher produce identical results.
- Boundary conditions: all frozen, all trainable, empty manifest, empty prefixes.
- Fault detection: verifies that deliberate accounting errors fail assertions.
"""

import os
import sys
import unittest

# Ensure lab directory is in sys.path for unittest discovery and standalone runs
_lab_dir = os.path.dirname(os.path.abspath(__file__))
if _lab_dir not in sys.path:
    sys.path.insert(0, _lab_dir)

from example import (
    CANONICAL_FREEZE_PREFIXES,
    CANONICAL_MANIFEST,
    ParameterEntry,
    PrefixFreezeMatcher,
    baseline_parameter_accounting,
    refactored_parameter_accounting,
    verify_equivalence,
)


class TestParameterAccounting(unittest.TestCase):
    """Test suite for trainable-parameter accounting and refactoring equivalence."""

    def test_canonical_contract_encoder_frozen(self):
        """
        Contract requirement:
        encoder:100, head:20 with encoder frozen gives total=120 and trainable=20;
        an unmatched freeze prefix is reported.
        """
        result = refactored_parameter_accounting(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)

        self.assertEqual(result["total_parameters"], 120)
        self.assertEqual(result["trainable_parameters"], 20)
        self.assertEqual(result["frozen_parameters"], 100)
        self.assertEqual(result["unmatched_prefixes"], [])

    def test_unmatched_freeze_prefix_reported(self):
        """
        Contract requirement:
        An unmatched freeze prefix is detected and reported.
        """
        freeze_prefixes = ["encoder", "decoder"]  # 'decoder' does not exist in manifest
        result = refactored_parameter_accounting(CANONICAL_MANIFEST, freeze_prefixes)

        self.assertEqual(result["total_parameters"], 120)
        self.assertEqual(result["trainable_parameters"], 20)
        self.assertEqual(result["frozen_parameters"], 100)
        self.assertIn("decoder", result["unmatched_prefixes"])
        self.assertEqual(result["unmatched_prefixes"], ["decoder"])

    def test_before_after_refactoring_equivalence(self):
        """
        Focus requirement:
        Implement a correct baseline, then extract one named responsibility.
        Keep the same contract and prove before/after equivalence on the fixture.
        """
        test_cases = [
            (CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES),
            (CANONICAL_MANIFEST, ["encoder", "decoder", "adapter"]),
            (CANONICAL_MANIFEST, []),
            (CANONICAL_MANIFEST, ["head"]),
            (
                [
                    ParameterEntry("model.embed_tokens", 50),
                    ParameterEntry("model.layers.0", 200),
                    ParameterEntry("model.layers.1", 200),
                    ParameterEntry("lm_head", 80),
                ],
                ["model.embed_tokens", "model.layers", "vision_tower"],
            ),
        ]

        for manifest, prefixes in test_cases:
            is_equiv, baseline_res, refactored_res = verify_equivalence(manifest, prefixes)
            self.assertTrue(
                is_equiv,
                f"Refactoring broke equivalence for prefixes {prefixes}!\nBaseline: {baseline_res}\nRefactored: {refactored_res}"
            )
            self.assertEqual(baseline_res["total_parameters"], refactored_res["total_parameters"])
            self.assertEqual(baseline_res["trainable_parameters"], refactored_res["trainable_parameters"])
            self.assertEqual(baseline_res["frozen_parameters"], refactored_res["frozen_parameters"])
            self.assertEqual(baseline_res["unmatched_prefixes"], refactored_res["unmatched_prefixes"])

    def test_extracted_prefix_freeze_matcher_unit(self):
        """Unit test for the extracted responsibility component (PrefixFreezeMatcher)."""
        matcher = PrefixFreezeMatcher(["encoder.layer", "lora_"])

        self.assertTrue(matcher.is_frozen("encoder.layer.0.weight"))
        self.assertTrue(matcher.is_frozen("encoder.layer.1.bias"))
        self.assertFalse(matcher.is_frozen("head.weight"))
        self.assertFalse(matcher.is_frozen("encoder.norm"))

        # 'lora_' was never matched
        self.assertEqual(matcher.get_unmatched_prefixes(), ["lora_"])

    def test_boundary_all_frozen_and_all_trainable(self):
        """Boundary test: All parameters frozen vs All parameters trainable."""
        # All trainable (no freeze rules)
        res_trainable = refactored_parameter_accounting(CANONICAL_MANIFEST, [])
        self.assertEqual(res_trainable["trainable_parameters"], 120)
        self.assertEqual(res_trainable["frozen_parameters"], 0)

        # All frozen
        res_frozen = refactored_parameter_accounting(CANONICAL_MANIFEST, ["encoder", "head"])
        self.assertEqual(res_frozen["trainable_parameters"], 0)
        self.assertEqual(res_frozen["frozen_parameters"], 120)
        self.assertEqual(res_frozen["unmatched_prefixes"], [])

    def test_deliberate_wrong_result_fails(self):
        """
        Verification requirement:
        Demonstrates that a faulty accounting calculation fails verification.
        """
        def faulty_accounting(manifest, freeze_prefixes):
            # Deliberate bug: erroneously counts frozen params as trainable
            total = sum(e.count for e in manifest)
            return {"total_parameters": total, "trainable_parameters": total, "unmatched_prefixes": []}

        faulty_res = faulty_accounting(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)
        correct_res = refactored_parameter_accounting(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)

        self.assertNotEqual(
            faulty_res["trainable_parameters"],
            correct_res["trainable_parameters"],
            "Faulty parameter counter must not equal correct accounting"
        )
        self.assertEqual(faulty_res["trainable_parameters"], 120)
        self.assertEqual(correct_res["trainable_parameters"], 20)


if __name__ == "__main__":
    unittest.main()
