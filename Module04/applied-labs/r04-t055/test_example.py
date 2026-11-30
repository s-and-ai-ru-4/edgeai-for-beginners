"""Tests for the platform-compatibility preflight checker (R04-T055).

Standard library only (`unittest`), small local fixtures, fully
offline and independent of real hardware. `python3 -m unittest
discover` exits non-zero automatically when any assertion below fails.
"""

import unittest

from example import (
    LESSON_MOBILE_REQUIREMENT,
    DeviceProfile,
    check_platform_compatibility,
)

# Local fixture matching the lesson's Step 2 mobile deployment target:
# `qnn-model-lib-generator -t aarch64-android ... --target_backends htp,gpu,cpu`
MATCHING_DEVICE = DeviceProfile(
    operating_system="android",
    architecture="aarch64",
    available_backends=frozenset({"htp", "gpu", "cpu"}),
)


class NormalScenarioTests(unittest.TestCase):
    """Normal case: a device profile that matches the lesson's fixture."""

    def test_matching_fixture_is_compatible(self) -> None:
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, MATCHING_DEVICE)
        self.assertTrue(result.compatible)
        self.assertIsNone(result.mismatched_field)
        self.assertEqual(result.missing_backends, frozenset())

    def test_a_wrong_compatible_flag_would_fail(self) -> None:
        """Demonstrates assertion sensitivity (not a real bug).

        If the checker ignored backends entirely, a device missing all
        of them would still be reported as compatible. This test pins
        the correct result and documents, via assertFalse, the kind of
        wrong result that would make other tests below fail.
        """
        no_backend_device = DeviceProfile(
            operating_system="android", architecture="aarch64", available_backends=frozenset()
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, no_backend_device)
        # A deliberately wrong expectation here would be `assertTrue`.
        self.assertFalse(result.compatible)


class BoundaryScenarioTests(unittest.TestCase):
    """Boundary case: a changed architecture fails and is named."""

    def test_changed_architecture_fails_and_is_named(self) -> None:
        wrong_arch_device = DeviceProfile(
            operating_system="android",
            architecture="x86_64",
            available_backends=frozenset({"htp", "gpu", "cpu"}),
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, wrong_arch_device)

        self.assertFalse(result.compatible)
        self.assertEqual(result.mismatched_field, "architecture")

    def test_changed_operating_system_fails_and_is_named(self) -> None:
        wrong_os_device = DeviceProfile(
            operating_system="linux",
            architecture="aarch64",
            available_backends=frozenset({"htp", "gpu", "cpu"}),
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, wrong_os_device)

        self.assertFalse(result.compatible)
        self.assertEqual(result.mismatched_field, "operating_system")

    def test_extra_backends_beyond_what_is_required_do_not_matter(self) -> None:
        extra_backend_device = DeviceProfile(
            operating_system="android",
            architecture="aarch64",
            available_backends=frozenset({"htp", "gpu", "cpu", "dsp"}),
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, extra_backend_device)
        self.assertTrue(result.compatible)


class FailureScenarioTests(unittest.TestCase):
    """Failure case: missing capabilities are reported, not guessed."""

    def test_one_missing_backend_is_reported_precisely(self) -> None:
        device = DeviceProfile(
            operating_system="android",
            architecture="aarch64",
            available_backends=frozenset({"htp", "cpu"}),  # gpu missing
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, device)

        self.assertFalse(result.compatible)
        self.assertEqual(result.mismatched_field, "required_backends")
        self.assertEqual(result.missing_backends, frozenset({"gpu"}))

    def test_all_backends_missing_are_reported_without_guessing(self) -> None:
        device = DeviceProfile(
            operating_system="android", architecture="aarch64", available_backends=frozenset()
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, device)

        self.assertFalse(result.compatible)
        self.assertEqual(result.mismatched_field, "required_backends")
        # All three required backends are reported - none assumed present.
        self.assertEqual(result.missing_backends, frozenset({"htp", "gpu", "cpu"}))

    def test_os_mismatch_takes_priority_and_does_not_also_report_backends(self) -> None:
        # When the OS itself is wrong, the checker stops there rather
        # than also speculating about backend availability.
        device = DeviceProfile(
            operating_system="linux", architecture="aarch64", available_backends=frozenset()
        )
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, device)

        self.assertEqual(result.mismatched_field, "operating_system")
        self.assertEqual(result.missing_backends, frozenset())


if __name__ == "__main__":
    unittest.main()
