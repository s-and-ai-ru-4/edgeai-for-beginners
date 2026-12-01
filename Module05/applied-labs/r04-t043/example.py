"""Teacher/student cross-entropy with a recorded per-step state trace.

Teaching example for Module05/02.SLMOps-Distillation.md (R04-T043).

Only the Python 3 standard library is used. No teacher model or student model
is trained, loaded or downloaded: the two probability vectors are supplied by
the caller, and the cross-entropy between them is computed directly.
"""

import math
from dataclasses import dataclass

# Small positive floor substituted for a student probability of zero (or for
# any value below it) so that log() stays finite.
FLOOR = 1e-12

# Tolerance used when checking that a vector sums to one.
SUM_TOLERANCE = 1e-9


class DistributionError(ValueError):
    """Raised when a supplied probability distribution is malformed."""


@dataclass(frozen=True)
class StepRecord:
    """The state recorded after one step, i.e. after one class index."""

    index: int
    teacher_p: float
    student_q: float
    effective_q: float
    floor_applied: bool
    term: float

    def as_dict(self):
        return {
            "index": self.index,
            "teacher_p": self.teacher_p,
            "student_q": self.student_q,
            "effective_q": self.effective_q,
            "floor_applied": self.floor_applied,
            "term": self.term,
        }


@dataclass(frozen=True)
class CrossEntropyResult:
    """The final cross-entropy plus the trace it was accumulated from."""

    teacher: tuple
    student: tuple
    floor: float
    value: float
    trace: tuple

    def as_dict(self):
        return {
            "teacher": list(self.teacher),
            "student": list(self.student),
            "floor": self.floor,
            "value": self.value,
            "trace": [step.as_dict() for step in self.trace],
        }


def validate_distribution(probabilities, name, tolerance=SUM_TOLERANCE):
    """Return ``probabilities`` as a tuple of floats, or raise DistributionError.

    Checks, in order: the vector is not empty, every entry is a finite number,
    no entry is negative, and the entries sum to one within ``tolerance``.
    """
    if not probabilities:
        raise DistributionError(f"{name} distribution is empty")

    values = []
    for index, value in enumerate(probabilities):
        number = float(value)
        if not math.isfinite(number):
            raise DistributionError(
                f"{name} distribution has a non-finite probability at index "
                f"{index}: {number}"
            )
        if number < 0:
            raise DistributionError(
                f"{name} distribution has a negative probability at index "
                f"{index}: {number}"
            )
        values.append(number)

    total = math.fsum(values)
    if abs(total - 1.0) > tolerance:
        raise DistributionError(
            f"{name} distribution sums to {total}, expected 1 within {tolerance}"
        )
    return tuple(values)


def cross_entropy_with_trace(teacher, student, floor=FLOOR):
    """Compute -sum(p * ln(max(q, floor))) and record the term for each class.

    ``teacher`` and ``student`` are probability vectors of the same length.
    The returned result holds the final value and a trace whose entries are the
    per-class terms, so the final value can be re-derived from the trace.
    """
    if floor <= 0:
        raise ValueError(f"floor must be positive, got {floor}")

    teacher_values = validate_distribution(teacher, "teacher")
    student_values = validate_distribution(student, "student")
    if len(teacher_values) != len(student_values):
        raise DistributionError(
            f"length mismatch: teacher has {len(teacher_values)} probabilities, "
            f"student has {len(student_values)}"
        )

    trace = []
    total = 0.0
    for index, (p, q) in enumerate(zip(teacher_values, student_values)):
        effective_q = q if q > floor else floor
        term = -p * math.log(effective_q)
        trace.append(
            StepRecord(
                index=index,
                teacher_p=p,
                student_q=q,
                effective_q=effective_q,
                floor_applied=effective_q != q,
                term=term,
            )
        )
        total += term

    return CrossEntropyResult(
        teacher=teacher_values,
        student=student_values,
        floor=floor,
        value=total,
        trace=tuple(trace),
    )


def trace_sum(result):
    """Sum of the recorded per-step terms."""
    return sum(step.term for step in result.trace)


def trace_invariant_error(result):
    """Distance between the trace sum and the final cross-entropy."""
    return abs(trace_sum(result) - result.value)


def main():
    teacher = (1.0, 0.0)
    student = (0.5, 0.5)
    result = cross_entropy_with_trace(teacher, student)

    print(f"teacher: {teacher}")
    print(f"student: {student}")
    print(f"floor: {result.floor:g}")
    for step in result.trace:
        print(
            "step {index}: p={p:g} q={q:g} term={term:.6f}".format(
                index=step.index, p=step.teacher_p, q=step.student_q, term=step.term
            )
        )
    print(f"trace sum: {trace_sum(result):.6f}")
    print(f"cross-entropy: {result.value:.6f}")
    print(f"ln(2): {math.log(2.0):.6f}")
    print(f"invariant difference: {trace_invariant_error(result):.3e}")

    floored = cross_entropy_with_trace((1.0, 0.0), (0.0, 1.0))
    print()
    print("student with a zero: (0, 1)")
    print(f"step 0 floor applied: {floored.trace[0].floor_applied}")
    print(f"step 0 effective q: {floored.trace[0].effective_q:g}")
    print(f"cross-entropy: {floored.value:.6f}")


if __name__ == "__main__":
    main()
