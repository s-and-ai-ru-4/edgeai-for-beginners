"""Tests for the model-manifest selection example (R04-T054).

Standard library only (`unittest`), small local fixtures, fully
offline. `python3 -m unittest discover -p "test_*.py"` exits non-zero
automatically when any assertion below fails.
"""

import unittest

from example import (
    LocalSyntheticManifestAdapter,
    ModelManifestEntry,
    ModelManifestProvider,
    select_eligible_models,
)

# Local fixture shared by several tests: the lesson's worked example.
FIXTURE_RAM_BUDGET_GB = 6.0
FIXTURE_REQUESTED_CONTEXT = 1024


class _EmptyManifestAdapter(ModelManifestProvider):
    """A second, independent adapter: an empty manifest."""

    def get_manifest(self):
        return []


class _FailingManifestAdapter(ModelManifestProvider):
    """Simulates a real manifest service being unreachable.

    This is the kind of real-service failure the deterministic local
    adapter does not, by itself, exercise: this separate adapter fills
    that gap for the failure-scenario test below.
    """

    def get_manifest(self):
        raise ConnectionError("simulated manifest service unavailable")


class NormalScenarioTests(unittest.TestCase):
    """Normal case: the lesson's worked fixture."""

    def test_only_fixture_a_is_admitted(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        result = select_eligible_models(
            provider, FIXTURE_RAM_BUDGET_GB, FIXTURE_REQUESTED_CONTEXT
        )

        self.assertEqual([entry.name for entry in result.eligible], ["Fixture A"])
        self.assertEqual([entry.name for entry, _ in result.excluded], ["Fixture B"])

    def test_excluded_entry_reports_why_it_failed(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        result = select_eligible_models(
            provider, FIXTURE_RAM_BUDGET_GB, FIXTURE_REQUESTED_CONTEXT
        )

        (_, reason) = result.excluded[0]
        self.assertIn("8.0GB RAM", reason)
        self.assertIn("budget is 6.0GB", reason)

    def test_a_wrong_eligible_list_would_fail(self) -> None:
        """Demonstrates assertion sensitivity (not a real bug).

        If selection ignored the RAM budget entirely, both fixtures
        would be admitted. This test pins the correct result and
        documents, via assertNotEqual, the kind of wrong result that
        would make `test_only_fixture_a_is_admitted` fail.
        """
        provider = LocalSyntheticManifestAdapter()
        result = select_eligible_models(
            provider, FIXTURE_RAM_BUDGET_GB, FIXTURE_REQUESTED_CONTEXT
        )
        wrong_result_example = ["Fixture A", "Fixture B"]
        self.assertNotEqual(
            [entry.name for entry in result.eligible], wrong_result_example
        )


class BoundaryScenarioTests(unittest.TestCase):
    """Boundary case: requirements that exactly equal the limits."""

    def test_ram_requirement_equal_to_budget_is_admitted(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        # Fixture A needs exactly 4GB; a 4GB budget should still admit it.
        result = select_eligible_models(provider, ram_budget_gb=4.0, requested_context=1024)
        self.assertIn("Fixture A", [entry.name for entry in result.eligible])

    def test_context_requirement_equal_to_max_is_admitted(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        # Fixture A supports exactly 2048 context; requesting exactly
        # that should still admit it.
        result = select_eligible_models(provider, ram_budget_gb=6.0, requested_context=2048)
        self.assertIn("Fixture A", [entry.name for entry in result.eligible])

    def test_one_gb_short_of_budget_excludes_fixture_b(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        result = select_eligible_models(provider, ram_budget_gb=7.0, requested_context=1024)
        self.assertEqual([entry.name for entry in result.eligible], ["Fixture A"])
        self.assertEqual([entry.name for entry, _ in result.excluded], ["Fixture B"])

    def test_empty_manifest_admits_nothing(self) -> None:
        provider = _EmptyManifestAdapter()
        result = select_eligible_models(provider, FIXTURE_RAM_BUDGET_GB, FIXTURE_REQUESTED_CONTEXT)
        self.assertEqual(result.eligible, [])
        self.assertEqual(result.excluded, [])


class FailureScenarioTests(unittest.TestCase):
    """Failure case: invalid inputs and a failing manifest dependency."""

    def test_zero_ram_budget_is_rejected(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        with self.assertRaises(ValueError):
            select_eligible_models(provider, 0.0, FIXTURE_REQUESTED_CONTEXT)

    def test_negative_ram_budget_is_rejected(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        with self.assertRaises(ValueError):
            select_eligible_models(provider, -1.0, FIXTURE_REQUESTED_CONTEXT)

    def test_zero_requested_context_is_rejected(self) -> None:
        provider = LocalSyntheticManifestAdapter()
        with self.assertRaises(ValueError):
            select_eligible_models(provider, FIXTURE_RAM_BUDGET_GB, 0)

    def test_failing_manifest_provider_propagates(self) -> None:
        """A provider behind the interface can fail; callers must see it.

        The deterministic local adapter never raises, so this separate
        failing adapter is what demonstrates real-service failure
        handling: the selection function must not swallow the error.
        """
        provider = _FailingManifestAdapter()
        with self.assertRaises(ConnectionError):
            select_eligible_models(provider, FIXTURE_RAM_BUDGET_GB, FIXTURE_REQUESTED_CONTEXT)


class InterfaceSubstitutionTests(unittest.TestCase):
    """Confirms selection logic depends only on the interface, not the adapter."""

    def test_a_second_independent_adapter_also_works(self) -> None:
        class _SingleEntryAdapter(ModelManifestProvider):
            def get_manifest(self):
                return [ModelManifestEntry(name="Solo", required_ram_gb=2.0, max_context=512)]

        result = select_eligible_models(_SingleEntryAdapter(), ram_budget_gb=4.0, requested_context=256)
        self.assertEqual([entry.name for entry in result.eligible], ["Solo"])


if __name__ == "__main__":
    unittest.main()
