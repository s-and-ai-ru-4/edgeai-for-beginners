"""Tests for the offline teacher/student cross-entropy example (R04-T043)."""

import math
import unittest

from example import (
    FLOOR,
    CrossEntropyResult,
    DistributionError,
    StepRecord,
    cross_entropy_with_trace,
    trace_invariant_error,
    trace_sum,
    validate_distribution,
)


class NormalCaseTests(unittest.TestCase):
    def test_teacher_one_hot_against_uniform_student_is_ln_two(self):
        result = cross_entropy_with_trace([1.0, 0.0], [0.5, 0.5])
        self.assertAlmostEqual(result.value, math.log(2.0), places=12)

    def test_trace_records_one_step_per_class(self):
        result = cross_entropy_with_trace([1.0, 0.0], [0.5, 0.5])
        self.assertEqual(len(result.trace), 2)
        self.assertEqual([step.index for step in result.trace], [0, 1])
        self.assertAlmostEqual(result.trace[0].term, math.log(2.0), places=12)
        self.assertEqual(result.trace[1].term, 0.0)
        self.assertFalse(result.trace[0].floor_applied)
        self.assertFalse(result.trace[1].floor_applied)

    def test_trace_sum_equals_final_value(self):
        result = cross_entropy_with_trace([0.7, 0.2, 0.1], [0.5, 0.3, 0.2])
        self.assertAlmostEqual(trace_sum(result), result.value, places=12)
        self.assertLess(trace_invariant_error(result), 1e-12)

    def test_each_recorded_term_follows_from_the_recorded_state(self):
        result = cross_entropy_with_trace([0.7, 0.2, 0.1], [0.5, 0.3, 0.2])
        for step in result.trace:
            expected = -step.teacher_p * math.log(max(step.student_q, result.floor))
            self.assertAlmostEqual(step.term, expected, places=12)
            self.assertAlmostEqual(step.effective_q, max(step.student_q, result.floor))

    def test_result_serialises_its_trace(self):
        result = cross_entropy_with_trace([1.0, 0.0], [0.5, 0.5])
        payload = result.as_dict()
        self.assertEqual(payload["teacher"], [1.0, 0.0])
        self.assertEqual(len(payload["trace"]), 2)
        self.assertIn("term", payload["trace"][0])


class BoundaryCaseTests(unittest.TestCase):
    def test_identical_one_hot_distributions_are_near_zero(self):
        result = cross_entropy_with_trace([1.0, 0.0], [1.0, 0.0])
        self.assertAlmostEqual(result.value, 0.0, places=12)
        self.assertLess(trace_invariant_error(result), 1e-12)

    def test_single_element_distribution_matching_exactly_is_zero(self):
        result = cross_entropy_with_trace([1.0], [1.0])
        self.assertEqual(len(result.trace), 1)
        self.assertEqual(result.value, 0.0)

    def test_single_element_distribution_records_one_step(self):
        # A one-element distribution must be [1.0] to sum to 1, so its only
        # valid single-class case is the exact match covered above; here the
        # point is that the trace stays consistent with one class.
        result = cross_entropy_with_trace([1.0], [1.0])
        self.assertEqual(len(result.trace), 1)
        self.assertFalse(result.trace[0].floor_applied)
        self.assertEqual(result.value, 0.0)
        self.assertLess(trace_invariant_error(result), 1e-12)

    def test_single_element_distribution_rejects_non_unit_probability(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([1.0], [0.25])

    def test_zero_in_student_uses_the_floor_instead_of_crashing(self):
        result = cross_entropy_with_trace([1.0, 0.0], [0.0, 1.0])
        first = result.trace[0]
        self.assertTrue(first.floor_applied)
        self.assertEqual(first.effective_q, FLOOR)
        self.assertAlmostEqual(result.value, -math.log(FLOOR), places=6)
        self.assertTrue(math.isfinite(result.value))
        self.assertLess(trace_invariant_error(result), 1e-12)

    def test_zero_where_teacher_is_also_zero_contributes_nothing(self):
        result = cross_entropy_with_trace([1.0, 0.0], [1.0, 0.0])
        second = result.trace[1]
        self.assertTrue(second.floor_applied)
        self.assertEqual(second.term, 0.0)
        self.assertAlmostEqual(result.value, 0.0, places=12)

    def test_distribution_within_tolerance_of_one_is_accepted(self):
        values = validate_distribution([0.5000000001, 0.4999999999], "student")
        self.assertEqual(len(values), 2)


class FailureCaseTests(unittest.TestCase):
    def test_negative_probability_is_rejected(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([1.5, -0.5], [0.5, 0.5])

    def test_distribution_not_summing_to_one_is_rejected(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([1.0, 0.0], [0.5, 0.4])

    def test_mismatched_lengths_are_rejected(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([0.5, 0.5], [0.5, 0.25, 0.25])

    def test_empty_input_is_rejected(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([], [])

    def test_non_finite_probability_is_rejected(self):
        with self.assertRaises(DistributionError):
            cross_entropy_with_trace([float("nan"), 1.0], [0.5, 0.5])

    def test_non_positive_floor_is_rejected(self):
        with self.assertRaises(ValueError):
            cross_entropy_with_trace([1.0, 0.0], [0.5, 0.5], floor=0.0)


if __name__ == "__main__":
    unittest.main()
