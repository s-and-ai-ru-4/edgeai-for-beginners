"""Platform-compatibility preflight, boundary-case extension (R04-T050).

Extends "Section 4: Edge AI Deployment Hardware Platforms"
(Module01/04.EdgeDeployment.md) with a small, runnable illustration of
a check a deployment pipeline would want to run *before* assuming a
given edge device can run a model package built for a particular
platform: does the device's declared platform actually match?

Status: TESTED, REAL EXECUTION. This module runs entirely on the
Python standard library, offline, with no network access and no real
edge hardware. It does not probe the machine it runs on (no
`platform.machine()`, no device queries) and makes no claim about real
hardware performance (the TOPS figures, power envelopes, etc. quoted
elsewhere in the lesson are not used or reproduced here). The
compatibility logic below is manifest-driven and fixture-based.

Lesson requirement this lab reads from (Module01/04.EdgeDeployment.md,
"### Windows AI PCs" -> "#### Qualcomm Snapdragon X Elite/Plus"):

    "The first generation of Windows Copilot+ PCs feature:
     - Hexagon NPU with 45+ TOPS of AI performance
     - Qualcomm Oryon CPU with up to 12 cores
     - Adreno GPU for graphics and additional AI acceleration"

That subsection explicitly names the operating system family
("Windows AI PCs" / "Windows Copilot+ PCs"), the specific named
platform ("Qualcomm Snapdragon X Elite/Plus"), and three processing
units (Hexagon NPU, Oryon CPU, Adreno GPU). This lab encodes that
exactly as `LESSON_WINDOWS_NPU_REQUIREMENT`: operating system
"windows", architecture "snapdragon_x_elite" (the lesson's own platform
name - not an instruction-set-architecture string the lesson never
states), and backends {"npu", "cpu", "gpu"}.

For the "changed architecture" boundary case, this lab reuses a second,
also-named platform from the very same "Windows AI PCs" subsection:
"#### Intel Core Ultra (Meteor Lake and beyond)" - so the mismatch
fixture is itself drawn from the lesson, not invented.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet, Optional


@dataclass(frozen=True)
class PlatformRequirement:
    """What a model package was built to run on, per the lesson text."""

    operating_system: str
    architecture: str
    required_backends: FrozenSet[str]


@dataclass(frozen=True)
class DeviceProfile:
    """A device's declared platform facts - not a probe of real hardware.

    In a real pipeline this would come from the device's own reported
    manifest, not from inspecting the machine the checker runs on.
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


# Module01/04.EdgeDeployment.md, "### Windows AI PCs" ->
# "#### Qualcomm Snapdragon X Elite/Plus": Hexagon NPU, Qualcomm Oryon
# CPU, Adreno GPU, on Windows Copilot+ PCs.
LESSON_WINDOWS_NPU_REQUIREMENT = PlatformRequirement(
    operating_system="windows",
    architecture="snapdragon_x_elite",
    required_backends=frozenset({"npu", "cpu", "gpu"}),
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
    """Small runnable demonstration against the lesson's Windows NPU fixture."""
    matching_device = DeviceProfile(
        operating_system="windows",
        architecture="snapdragon_x_elite",
        available_backends=frozenset({"npu", "cpu", "gpu"}),
    )
    # A different, also lesson-named Windows AI PC platform (Intel Core
    # Ultra) in place of the required Snapdragon X Elite.
    changed_architecture_device = DeviceProfile(
        operating_system="windows",
        architecture="intel_core_ultra",
        available_backends=frozenset({"npu", "cpu", "gpu"}),
    )
    missing_capability_device = DeviceProfile(
        operating_system="windows",
        architecture="snapdragon_x_elite",
        available_backends=frozenset({"npu", "cpu"}),  # gpu missing
    )

    for label, device in [
        ("matching fixture", matching_device),
        ("changed architecture", changed_architecture_device),
        ("missing capability", missing_capability_device),
    ]:
        result = check_platform_compatibility(LESSON_WINDOWS_NPU_REQUIREMENT, device)
        print(f"{label}: compatible={result.compatible}", end="")
        if result.mismatched_field:
            print(f", mismatched_field={result.mismatched_field!r}", end="")
        if result.missing_backends:
            print(f", missing_backends={sorted(result.missing_backends)}", end="")
        print()


if __name__ == "__main__":
    _demo()
