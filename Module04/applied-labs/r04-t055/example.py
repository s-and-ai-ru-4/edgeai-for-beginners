"""Platform-compatibility preflight checker (R04-T055).

Extends "Section 7: Qualcomm QNN (Qualcomm Neural Network) Optimization
Suite" (Module04/07.QualcommQNN.md) with a small, runnable illustration
of a check a deployment pipeline would want to run *before* attempting
to load a compiled model library: does this device profile actually
match what the model was built for?

Status: TESTED, REAL EXECUTION. This module runs entirely on the
Python standard library, with no network access and no real Qualcomm
hardware or SDK. It does not call `qnn-model-lib-generator`, does not
probe the real machine it runs on (no `platform.machine()`, no device
queries), and makes no claim about actual QNN performance, hardware
behavior, or the "up to 15x" speedups quoted elsewhere in the lesson.
The compatibility logic below is manifest-driven and fixture-based:
everything it checks is given to it explicitly, so it stays
independent of whatever real hardware this file happens to run on.

Lesson requirements this lab reads from:
    Section 7, "Step 2: Multi-Backend Optimization" shows the mobile
    deployment target built with:

        qnn-model-lib-generator \\
            -t aarch64-android \\
            ... \\
            --target_backends htp,gpu,cpu

    That target triple and backend list is encoded below as
    `LESSON_MOBILE_REQUIREMENT`: operating system "android",
    architecture "aarch64", and the backends "htp", "gpu", "cpu".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet, Optional


@dataclass(frozen=True)
class PlatformRequirement:
    """What a compiled model library was built to run on.

    Mirrors the `-t <arch>-<os>-...` target triple and
    `--target_backends` flags shown in the lesson's QNN build commands.
    """

    operating_system: str
    architecture: str
    required_backends: FrozenSet[str]


@dataclass(frozen=True)
class DeviceProfile:
    """A device's declared platform facts - not a probe of real hardware.

    In a real pipeline this would come from a device's own reported
    manifest (e.g. a build config or provisioning record), not from
    inspecting the machine the checker itself runs on.
    """

    operating_system: str
    architecture: str
    available_backends: FrozenSet[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class CompatibilityResult:
    """Outcome of a preflight compatibility check."""

    compatible: bool
    mismatched_field: Optional[str]
    missing_backends: FrozenSet[str]


# The lesson's own Step 2 mobile deployment target (Section 7):
# `qnn-model-lib-generator -t aarch64-android ... --target_backends htp,gpu,cpu`
LESSON_MOBILE_REQUIREMENT = PlatformRequirement(
    operating_system="android",
    architecture="aarch64",
    required_backends=frozenset({"htp", "gpu", "cpu"}),
)


def check_platform_compatibility(
    requirement: PlatformRequirement, device: DeviceProfile
) -> CompatibilityResult:
    """Check whether `device` can run a model built for `requirement`.

    Checks are applied in order, and the check stops at the first
    mismatch found, naming that field rather than guessing or
    reporting several unrelated problems at once:

    1. Operating system must match exactly.
    2. Architecture must match exactly.
    3. Every backend in `requirement.required_backends` must be present
       in `device.available_backends`; any missing ones are reported
       explicitly (never assumed to be present).
    """
    if device.operating_system != requirement.operating_system:
        return CompatibilityResult(
            compatible=False,
            mismatched_field="operating_system",
            missing_backends=frozenset(),
        )

    if device.architecture != requirement.architecture:
        return CompatibilityResult(
            compatible=False,
            mismatched_field="architecture",
            missing_backends=frozenset(),
        )

    missing_backends = requirement.required_backends - device.available_backends
    if missing_backends:
        return CompatibilityResult(
            compatible=False,
            mismatched_field="required_backends",
            missing_backends=frozenset(missing_backends),
        )

    return CompatibilityResult(
        compatible=True, mismatched_field=None, missing_backends=frozenset()
    )


def _demo() -> None:
    """Small runnable demonstration against the lesson's mobile target."""
    matching_device = DeviceProfile(
        operating_system="android",
        architecture="aarch64",
        available_backends=frozenset({"htp", "gpu", "cpu"}),
    )
    wrong_architecture_device = DeviceProfile(
        operating_system="android",
        architecture="x86_64",
        available_backends=frozenset({"htp", "gpu", "cpu"}),
    )
    missing_backend_device = DeviceProfile(
        operating_system="android",
        architecture="aarch64",
        available_backends=frozenset({"htp"}),
    )

    for label, device in [
        ("matching fixture", matching_device),
        ("changed architecture", wrong_architecture_device),
        ("missing backends", missing_backend_device),
    ]:
        result = check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, device)
        print(f"{label}: compatible={result.compatible}", end="")
        if result.mismatched_field:
            print(f", mismatched_field={result.mismatched_field!r}", end="")
        if result.missing_backends:
            print(f", missing_backends={sorted(result.missing_backends)}", end="")
        print()


if __name__ == "__main__":
    _demo()
