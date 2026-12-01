"""R04-T039: symmetric signed-int8 quantization error budget (local, deterministic).

TEACHING APPROXIMATION: this is a plain symmetric int8 quantizer with a
user-supplied positive scale.  It is NOT BitNet's real ternary / 1.58-bit
scheme and NOT a trained model.  Real quantization pipelines learn or
calibrate the scale from data and may use asymmetric ranges, per-channel
scaling, or non-uniform mappings.

Rounding policy: Python's built-in round() is used.  round() uses
banker's rounding (round-half-to-even), which reduces bias over many
values compared with always rounding half up.
"""

QUANTIZER_LABEL = (
    "symmetric signed-int8 (teaching approximation, "
    "not BitNet's real ternary/1.58-bit scheme)"
)

INT8_MIN = -127
INT8_MAX = 127


def quantize(values, scale):
    """Quantize a list of floats to signed int8 with the given scale.

    q = clamp(round(value / scale), -127, 127)

    Parameters
    ----------
    values : list[float]
        Input floating-point values.
    scale : float
        Positive scale factor.  Each float is divided by *scale* before
        rounding and clipping.

    Returns
    -------
    list[int]
        Quantized int8 values in [-127, 127].

    Raises
    ------
    ValueError
        If *scale* is zero or negative.
    """
    if scale <= 0:
        raise ValueError("scale must be positive")
    quantized = []
    for v in values:
        q = round(v / scale)
        q = max(INT8_MIN, min(INT8_MAX, q))
        quantized.append(q)
    return quantized


def dequantize(quantized, scale):
    """Reconstruct floats from quantized int8 values.

    reconstructed = q * scale

    Parameters
    ----------
    quantized : list[int]
        Quantized int8 values.
    scale : float
        The same positive scale used during quantization.

    Returns
    -------
    list[float]
        Reconstructed floating-point values.

    Raises
    ------
    ValueError
        If *scale* is zero or negative.
    """
    if scale <= 0:
        raise ValueError("scale must be positive")
    return [q * scale for q in quantized]


def reconstruction_error(original, reconstructed):
    """Compute per-element absolute reconstruction error.

    Parameters
    ----------
    original : list[float]
        Original floating-point values.
    reconstructed : list[float]
        Reconstructed values after quantize → dequantize.

    Returns
    -------
    list[float]
        Absolute errors |original - reconstructed| for each element.
    """
    return [abs(o - r) for o, r in zip(original, reconstructed)]


if __name__ == "__main__":
    values = [-1, 0, 1]
    scale = 0.1
    q = quantize(values, scale)
    deq = dequantize(q, scale)
    err = reconstruction_error(values, deq)
    print(f"values:        {values}")
    print(f"scale:         {scale}")
    print(f"quantized:     {q}")
    print(f"reconstructed: {deq}")
    print(f"errors:        {err}")
    print(f"quantizer:     {QUANTIZER_LABEL}")
