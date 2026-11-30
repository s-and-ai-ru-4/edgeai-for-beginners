"""Tests for the signed-int8 teaching quantizer (R04-T053).

Standard library only (`unittest`), small local fixtures, no network or
hardware access. `python3 -m unittest` exits non-zero automatically
when any assertion below fails, which is what the task's checks rely
on.
"""

import unittest

from example import (
    QUANT_MAX,
    QUANT_MIN,
    compare_quantizers,
    dequantize_int8,
    independent_round_half_away_from_zero,
    quantize_int8,
)

# Local fixture shared by several tests: the lesson's worked example.
FIXTURE_VALUES = [-1, 0, 1]
FIXTURE_SCALE = 0.1
FIXTURE_EXPECTED_QUANTIZED = [-10, 0, 10]


class NormalScenarioTests(unittest.TestCase):
    """Normal case: values comfortably inside the quantized range."""

    def test_fixture_quantizes_as_expected(self) -> None:
        quantized = [quantize_int8(v, FIXTURE_SCALE) for v in FIXTURE_VALUES]
        self.assertEqual(quantized, FIXTURE_EXPECTED_QUANTIZED)

    def test_fixture_reconstructs_exactly(self) -> None:
        quantized = [quantize_int8(v, FIXTURE_SCALE) for v in FIXTURE_VALUES]
        reconstructed = [dequantize_int8(q, FIXTURE_SCALE) for q in quantized]
        self.assertEqual(reconstructed, [float(v) for v in FIXTURE_VALUES])

    def test_a_wrong_expected_quantized_list_would_fail(self) -> None:
        """Demonstrates assertion sensitivity (not a real bug).

        If the quantizer silently dropped the sign, or used the wrong
        scale, the fixture [-1, 0, 1] would NOT produce [-10, 0, 10].
        This test pins the correct result and documents, via the
        assertNotEqual below, the kind of wrong result that would make
        `test_fixture_quantizes_as_expected` fail.
        """
        quantized = [quantize_int8(v, FIXTURE_SCALE) for v in FIXTURE_VALUES]
        wrong_result_example = [10, 0, 10]  # sign dropped on the first value
        self.assertNotEqual(quantized, wrong_result_example)


class BoundaryScenarioTests(unittest.TestCase):
    """Boundary case: values that exceed the representable int8 range."""

    def test_value_of_20_clips_to_max(self) -> None:
        self.assertEqual(quantize_int8(20, FIXTURE_SCALE), QUANT_MAX)

    def test_value_of_minus_20_clips_to_min(self) -> None:
        self.assertEqual(quantize_int8(-20, FIXTURE_SCALE), QUANT_MIN)

    def test_value_exactly_at_max_scale_is_not_clipped(self) -> None:
        # 127 * 0.1 = 12.7 -> quantizes back to exactly 127, no clipping needed.
        self.assertEqual(quantize_int8(12.7, FIXTURE_SCALE), QUANT_MAX)

    def test_dequantize_of_clipped_value_reflects_the_clip(self) -> None:
        quantized = quantize_int8(20, FIXTURE_SCALE)
        reconstructed = dequantize_int8(quantized, FIXTURE_SCALE)
        # 127 * 0.1, not 20: the clip is visible after the round trip.
        self.assertAlmostEqual(reconstructed, 12.7, places=9)


class FailureScenarioTests(unittest.TestCase):
    """Failure case: invalid inputs must be rejected, not silently used."""

    def test_zero_scale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            quantize_int8(1, 0.0)

    def test_negative_scale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            quantize_int8(1, -0.1)

    def test_dequantize_also_rejects_nonpositive_scale(self) -> None:
        with self.assertRaises(ValueError):
            dequantize_int8(10, 0.0)


class ComparisonTests(unittest.TestCase):
    """Compares the direct implementation with an independent calculation."""

    def test_direct_and_independent_quantizers_agree_on_fixture(self) -> None:
        comparisons = compare_quantizers(FIXTURE_VALUES, FIXTURE_SCALE)
        self.assertTrue(all(c.agrees for c in comparisons))
        self.assertEqual(
            [c.direct_result for c in comparisons], FIXTURE_EXPECTED_QUANTIZED
        )

    def test_direct_and_independent_quantizers_agree_on_boundary_value(self) -> None:
        direct = quantize_int8(20, FIXTURE_SCALE)
        independent = independent_round_half_away_from_zero(20, FIXTURE_SCALE)
        self.assertEqual(direct, independent)
        self.assertEqual(direct, QUANT_MAX)

    def test_comparison_is_order_preserving(self) -> None:
        values = [1, -1, 0]
        comparisons = compare_quantizers(values, FIXTURE_SCALE)
        self.assertEqual([c.value for c in comparisons], values)


if __name__ == "__main__":
    unittest.main()
