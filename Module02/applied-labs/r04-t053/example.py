"""Symmetric signed-int8 teaching quantizer (R04-T053).

Extends "Section 4: BitNET Family Fundamentals"
(Module02/04.BitNETFamily.md) with a small, runnable illustration of the
*idea* behind the quantization error budget: converting a float value to
a small integer range and back, and seeing how much (if anything) is
lost in the round trip.

Status: TESTED, REAL EXECUTION. This module runs entirely on the
Python standard library (`math`, no third-party packages, no network,
no GPU). It does not call bitnet.cpp, does not load a BitNET model, and
makes no claim about real hardware speedups, energy savings, or trained
model accuracy - those numbers, quoted elsewhere in the lesson, come
from Microsoft's published BitNET research and are illustrative only in
this lab. What is demonstrated here - the arithmetic of clip-and-round
int8 quantization - is exact and independently verifiable by running
this file and its tests.

Quantization scheme (symmetric, signed int8):
    quantized = clip(round(value / scale), -127, 127)
    reconstructed = quantized * scale

`scale` must be a positive float. The valid quantized range is
[-127, 127] (127 levels each side of zero, matching a *symmetric*
8-bit signed quantizer that reserves -128 to keep the range balanced
around zero - the real BitNET family uses a different, ternary
{-1, 0, +1} weight scheme; this quantizer is a separate, simpler
teaching tool for the general idea of a quantization error budget).
"""

from __future__ import annotations

from dataclasses import dataclass

QUANT_MIN = -127
QUANT_MAX = 127


def quantize_int8(value: float, scale: float) -> int:
    """Quantize a float to a signed int8 in [-127, 127] using `scale`.

    Raises:
        ValueError: if `scale` is not strictly positive.
    """
    if scale <= 0:
        raise ValueError("scale must be a positive number")

    scaled = value / scale
    rounded = round(scaled)  # banker's rounding (round-half-to-even)

    if rounded < QUANT_MIN:
        return QUANT_MIN
    if rounded > QUANT_MAX:
        return QUANT_MAX
    return rounded


def dequantize_int8(quantized: int, scale: float) -> float:
    """Reconstruct an approximate float from a quantized int8 value.

    Raises:
        ValueError: if `scale` is not strictly positive.
    """
    if scale <= 0:
        raise ValueError("scale must be a positive number")
    return quantized * scale


def independent_round_half_away_from_zero(value: float, scale: float) -> int:
    """A deliberately simpler, independently-written quantizer.

    This exists only to cross-check `quantize_int8` on the same inputs.
    Instead of Python's built-in `round()` (round-half-to-even), it
    rounds halves away from zero using basic arithmetic, then applies
    the same clip. For every value used in this lab's fixtures (none of
    which lands exactly on a `.5` boundary after scaling) both rounding
    rules agree, so matching results here are a genuine, independent
    confirmation rather than a restatement of the same code path.

    Raises:
        ValueError: if `scale` is not strictly positive.
    """
    if scale <= 0:
        raise ValueError("scale must be a positive number")

    scaled = value / scale
    if scaled >= 0:
        rounded = int(scaled + 0.5)
    else:
        rounded = int(scaled - 0.5)

    if rounded < QUANT_MIN:
        return QUANT_MIN
    if rounded > QUANT_MAX:
        return QUANT_MAX
    return rounded


@dataclass(frozen=True)
class QuantizationComparison:
    """Result of comparing the two quantizers on one input value."""

    value: float
    scale: float
    direct_result: int
    independent_result: int

    @property
    def agrees(self) -> bool:
        return self.direct_result == self.independent_result


def compare_quantizers(values, scale: float) -> list:
    """Run both quantizers on the same inputs and report agreement.

    Returns a list of `QuantizationComparison`, one per value, in the
    same order as `values`. This is the "compare two approaches" check
    the lesson link points to: identical inputs, two independently
    computed results, side by side.
    """
    return [
        QuantizationComparison(
            value=value,
            scale=scale,
            direct_result=quantize_int8(value, scale),
            independent_result=independent_round_half_away_from_zero(value, scale),
        )
        for value in values
    ]


def _demo() -> None:
    """Small runnable demonstration matching the lesson's fixture."""
    fixture = [-1, 0, 1]
    scale = 0.1

    print(f"Fixture inputs: {fixture}, scale={scale}")
    quantized = [quantize_int8(v, scale) for v in fixture]
    print(f"Quantized:      {quantized}")

    reconstructed = [dequantize_int8(q, scale) for q in quantized]
    print(f"Reconstructed:  {reconstructed}")
    print(f"Exact round trip: {reconstructed == [float(v) for v in fixture]}")

    comparisons = compare_quantizers(fixture, scale)
    print("\nDirect vs. independent calculation (same inputs):")
    for c in comparisons:
        print(
            f"  value={c.value!r:>4} -> direct={c.direct_result:>4}, "
            f"independent={c.independent_result:>4}, agrees={c.agrees}"
        )

    print("\nBoundary case: value=20 clips to QUANT_MAX")
    print(f"  quantize_int8(20, {scale}) = {quantize_int8(20, scale)}")

    print("\nFailure case: nonpositive scale is rejected")
    try:
        quantize_int8(1, 0.0)
    except ValueError as exc:
        print(f"  quantize_int8(1, 0.0) raised ValueError: {exc}")


if __name__ == "__main__":
    _demo()
