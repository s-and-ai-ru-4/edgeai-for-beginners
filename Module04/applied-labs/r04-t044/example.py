"""Optimization-stage ordering and artifact provenance with an offline adapter.

The optimization pipeline described in Module04/04.openvino.md has a fixed order:
export writes an OpenVINO IR artifact, quantization consumes that IR, and the
benchmark measures the quantized artifact. A plan is only meaningful if the
stages appear in that order *and* every stage consumes an artifact that already
exists (the input model, or the output of an earlier stage).

So each plan entry declares the artifact it will produce:

    {"stage": "quantize", "input": "export-1", "output": "quantize-1"}

Those declared IDs are what makes the whole plan checkable up front: validation
never has to run a stage to learn its output.

The real work is done by an external dependency (the OpenVINO toolkit). Here that
dependency is behind a single callable:

    adapter(stage, input_artifact_id) -> output_artifact_id

Everything in this file is Python 3 standard library only. DeterministicAdapter
is a simulation: it never imports OpenVINO, never reads a model and never
measures latency.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Iterable, Mapping, Sequence

STAGE_ORDER: tuple[str, ...] = ("export", "quantize", "benchmark")

#: The artifact that exists before the plan starts.
DEFAULT_INITIAL_ARTIFACTS: tuple[str, ...] = ("base-model",)

#: The external dependency, reduced to the one call the runner is allowed to make.
Adapter = Callable[[str, str], str]


class PlanValidationError(ValueError):
    """Raised when a plan is rejected before any stage executes."""


@dataclass(frozen=True)
class StageRecord:
    """What one executed stage consumed and produced."""

    stage: str
    input_artifact_id: str
    output_artifact_id: str

    def as_dict(self) -> dict:
        return asdict(self)


def _read_entry(entry: Mapping, position: int) -> tuple[str, str, str]:
    if not isinstance(entry, Mapping):
        raise PlanValidationError(f"plan entry {position} is not a mapping: {entry!r}")
    missing = [key for key in ("stage", "input", "output") if key not in entry]
    if missing:
        raise PlanValidationError(
            f"plan entry {position} is missing {', '.join(missing)}: {entry!r}"
        )
    return entry["stage"], entry["input"], entry["output"]


def validate_plan(
    plan: Sequence[Mapping],
    known_artifacts: Iterable[str] = DEFAULT_INITIAL_ARTIFACTS,
) -> list[tuple[str, str, str]]:
    """Return ``[(stage, input_artifact_id, output_artifact_id), ...]``.

    Raises PlanValidationError instead of returning anything when the plan is
    invalid.

    Rules:
      * every stage is one of STAGE_ORDER;
      * stages run in STAGE_ORDER order (no stage repeats, none goes backwards);
      * every stage's input artifact already exists -- either it was supplied up
        front, or an earlier stage in the plan declared it as its output.

    An empty plan is accepted and yields no stages: there is nothing to run, so
    there is nothing to order or resolve.
    """

    known = set(known_artifacts)
    resolved: list[tuple[str, str, str]] = []
    previous: str | None = None

    for position, entry in enumerate(plan):
        stage, input_id, output_id = _read_entry(entry, position)

        if stage not in STAGE_ORDER:
            raise PlanValidationError(
                f"unknown stage {stage!r}; expected one of {', '.join(STAGE_ORDER)}"
            )

        if previous is not None and STAGE_ORDER.index(stage) <= STAGE_ORDER.index(previous):
            raise PlanValidationError(
                f"stage {stage!r} cannot follow {previous!r}; "
                f"the order is {', '.join(STAGE_ORDER)}"
            )

        if input_id not in known:
            raise PlanValidationError(
                f"stage {stage!r} references unknown artifact {input_id!r}"
            )

        resolved.append((stage, input_id, output_id))
        known.add(output_id)
        previous = stage

    return resolved


def run_plan(
    plan: Sequence[Mapping],
    adapter: Adapter,
    initial_artifacts: Iterable[str] = DEFAULT_INITIAL_ARTIFACTS,
) -> list[StageRecord]:
    """Validate ``plan``, then execute it through ``adapter``.

    The plan is validated in full first, so a rejected plan never calls the
    external dependency. Each stage records the artifact ID it consumed and the
    one the adapter reported it produced.
    """

    known = set(initial_artifacts)
    steps = validate_plan(plan, known)

    records: list[StageRecord] = []
    for stage, input_id, declared_output_id in steps:
        output_id = adapter(stage, input_id)
        if not isinstance(output_id, str) or not output_id:
            raise RuntimeError(
                f"adapter returned an unusable artifact id for stage {stage!r}: {output_id!r}"
            )
        if output_id != declared_output_id:
            raise RuntimeError(
                f"stage {stage!r} declared artifact {declared_output_id!r} "
                f"but the adapter produced {output_id!r}"
            )
        records.append(StageRecord(stage, input_id, output_id))
        known.add(output_id)

    return records


class DeterministicAdapter:
    """A stand-in for the OpenVINO toolkit. It simulates; it does not compute.

    Artifact IDs are predictable: the first export returns ``export-1``, the
    first quantize returns ``quantize-1``, and so on. Repeated stages continue
    the per-stage counter (``export-2``), which is deterministic for a given
    call sequence.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self._counts: dict[str, int] = {}

    def __call__(self, stage: str, input_artifact_id: str) -> str:
        self.calls.append((stage, input_artifact_id))
        count = self._counts.get(stage, 0) + 1
        self._counts[stage] = count
        return f"{stage}-{count}"


ACCEPTED_PLAN: list[dict] = [
    {"stage": "export", "input": "base-model", "output": "export-1"},
    {"stage": "quantize", "input": "export-1", "output": "quantize-1"},
    {"stage": "benchmark", "input": "quantize-1", "output": "benchmark-1"},
]

REJECTED_PLAN: list[dict] = [
    {"stage": "benchmark", "input": "base-model", "output": "benchmark-1"},
    {"stage": "quantize", "input": "base-model", "output": "quantize-1"},
]


def _describe(plan: Sequence[Mapping]) -> str:
    return "[" + ", ".join(str(entry.get("stage")) for entry in plan) + "]"


def main() -> int:
    adapter = DeterministicAdapter()

    print(f"optimization plan: {_describe(ACCEPTED_PLAN)}")
    print("validated before execution; each stage records its input and output artifact:")
    for record in run_plan(ACCEPTED_PLAN, adapter):
        print(
            f"  {record.stage:<10}{record.input_artifact_id:<14}"
            f"-> {record.output_artifact_id}"
        )
    print(f"accepted: {len(adapter.calls)} stages recorded")

    print()
    print(f"optimization plan: {_describe(REJECTED_PLAN)}")
    try:
        run_plan(REJECTED_PLAN, DeterministicAdapter())
    except PlanValidationError as error:
        print(f"rejected: {error}")
    else:
        print("unexpectedly accepted")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
