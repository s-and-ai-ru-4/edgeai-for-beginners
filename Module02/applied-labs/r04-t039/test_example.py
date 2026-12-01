import unittest

from example import quantize, dequantize, reconstruction_error, QUANTIZER_LABEL


# ── Explicit expected-result table ────────────────────────────────────
# (values, scale, expected_quantized, expected_reconstructed, expected_errors)
CASES = [
    # Required fixture: [-1, 0, 1] with scale 0.1
    ([-1, 0, 1], 0.1, [-10, 0, 10], [-1.0, 0.0, 1.0], [0.0, 0.0, 0.0]),
    # Clipping: 20 / 0.1 = 200 → clipped to 127
    ([20], 0.1, [127], [12.7], [7.3]),
    # Clipping negative: -20 / 0.1 = -200 → clipped to -127
    ([-20], 0.1, [-127], [-12.7], [7.3]),
    # Exact edge: 12.7 / 0.1 = 127, no clipping
    ([12.7], 0.1, [127], [12.7], [0.0]),
    # Just above: 12.8 / 0.1 = 128 → clipped to 127
    ([12.8], 0.1, [127], [12.7], [0.10000000000000142]),
    # Zero values
    ([0, 0, 0], 1.0, [0, 0, 0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]),
    # Scale = 1.0 passthrough for small ints
    ([5, -5], 1.0, [5, -5], [5.0, -5.0], [0.0, 0.0]),
]


class TestQuantize(unittest.TestCase):
    """Core quantization tests against the expected-result table."""

    def test_expected_table(self):
        for values, scale, exp_q, exp_deq, exp_err in CASES:
            with self.subTest(values=values, scale=scale):
                q = quantize(values, scale)
                self.assertEqual(q, exp_q)
                deq = dequantize(q, scale)
                for got, want in zip(deq, exp_deq):
                    self.assertAlmostEqual(got, want, places=10)
                err = reconstruction_error(values, deq)
                for got, want in zip(err, exp_err):
                    self.assertAlmostEqual(got, want, places=10)


class TestBoundary(unittest.TestCase):
    """Boundary and clipping behaviour."""

    def test_clip_positive_to_127(self):
        """Value 20 with scale 0.1 clips to 127."""
        self.assertEqual(quantize([20], 0.1), [127])

    def test_clip_negative_to_minus127(self):
        """Value -20 with scale 0.1 clips to -127."""
        self.assertEqual(quantize([-20], 0.1), [-127])

    def test_exact_edge_no_clip(self):
        """12.7 / 0.1 == 127 exactly, no clipping needed."""
        self.assertEqual(quantize([12.7], 0.1), [127])

    def test_just_above_edge_clips(self):
        """12.8 / 0.1 == 128 → clipped to 127."""
        self.assertEqual(quantize([12.8], 0.1), [127])

    def test_reconstruction_error_from_clipping(self):
        """Clipping 20 to 127 produces reconstruction error of 7.3."""
        q = quantize([20], 0.1)
        deq = dequantize(q, 0.1)
        err = reconstruction_error([20], deq)
        self.assertAlmostEqual(err[0], 7.3, places=10)

    def test_no_error_in_range(self):
        """Values that round-trip exactly have zero error."""
        q = quantize([-1, 0, 1], 0.1)
        deq = dequantize(q, 0.1)
        err = reconstruction_error([-1, 0, 1], deq)
        self.assertEqual(err, [0.0, 0.0, 0.0])


class TestFailure(unittest.TestCase):
    """Non-positive scale must be rejected."""

    def test_zero_scale_rejected(self):
        with self.assertRaises(ValueError):
            quantize([1], 0)

    def test_negative_scale_rejected(self):
        with self.assertRaises(ValueError):
            quantize([1], -0.5)

    def test_zero_scale_dequantize_rejected(self):
        with self.assertRaises(ValueError):
            dequantize([1], 0)

    def test_negative_scale_dequantize_rejected(self):
        with self.assertRaises(ValueError):
            dequantize([1], -1)


class TestAppliedQuestions(unittest.TestCase):
    """Executable checks for the three applied questions in README.md."""

    def test_q1_predict_output(self):
        """Q1: Predict the quantized output of [−1, 0, 1] with scale 0.1.

        Rationale: each value v is divided by 0.1 → [−10, 0, 10], all
        within [−127, 127], so no clipping occurs.  round() does not
        change integer-valued results.
        """
        self.assertEqual(quantize([-1, 0, 1], 0.1), [-10, 0, 10])

    def test_q2_diagnose_failure(self):
        """Q2: Why does value 20 with scale 0.1 reconstruct as 12.7, not 20?

        Rationale: 20 / 0.1 = 200 which exceeds 127, so it is clipped to
        127.  Dequantizing gives 127 * 0.1 = 12.7.  The reconstruction
        error is |20 − 12.7| = 7.3, entirely caused by clipping.
        """
        q = quantize([20], 0.1)
        self.assertEqual(q, [127])            # clipped
        deq = dequantize(q, 0.1)
        self.assertAlmostEqual(deq[0], 12.7, places=10)  # reconstructed
        err = reconstruction_error([20], deq)
        self.assertAlmostEqual(err[0], 7.3, places=10)   # error

    def test_q3_boundary_policy(self):
        """Q3: Should the quantizer clip to 127 or saturate to 128?

        Rationale: signed int8 uses [−128, 127], but symmetric quantizers
        typically restrict to [−127, 127] so that the positive and
        negative ranges are equal (|INT8_MIN| == INT8_MAX).  This avoids
        an asymmetric representable range that would bias the zero point.
        The assertion checks that the implementation clips to 127, not 128.
        """
        self.assertEqual(quantize([20], 0.1), [127])   # not 128
        self.assertEqual(quantize([-20], 0.1), [-127])  # not -128


class TestLabel(unittest.TestCase):
    """The quantizer label must say it is an approximation."""

    def test_label_says_approximation(self):
        self.assertIn("approximation", QUANTIZER_LABEL)

    def test_label_says_not_bitnet(self):
        self.assertIn("not BitNet", QUANTIZER_LABEL)


if __name__ == "__main__":
    unittest.main()
