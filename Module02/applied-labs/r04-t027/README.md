# Applied Lab R04-T027: Model Manifest Selection — Worked Example with Checks

> **Lesson Reference:** [Module 02 - Section 1: Microsoft Phi Model Family Fundamentals](../../01.PhiFamily.md#applied-lab-r04-t027-synthetic-model-manifest-selection)
> **Student:** Naitik Das (2601010445)
> **Task:** R04-T027 · 5 of 5

---

## 1. Overview & Context

Selecting the right model variant for edge or on-device deployment requires evaluating each candidate against two hard constraints:

1. **RAM budget** – the device's available memory must meet or exceed the model's minimum requirement.
2. **Context window** – the model's maximum context length must meet or exceed the application's requested context.

This lab implements selection logic over a synthetic manifest, narrates a full step-by-step worked explanation, and executes the exact example as a regression test to prevent output drift.

---

## 2. Scope & Simplifications (Teaching Mock Disclaimer)

> [!IMPORTANT]
> **Educational Mock Data:**
> `Fixture A` and `Fixture B` are synthetic teaching fixtures.  They are **not** benchmarks or specifications for any real Phi model (Phi-3-mini, Phi-4, etc.), and they do not reflect physical hardware memory footprints, quantisation overheads, or KV-cache dynamics.
>
> **Prerequisites:** Python 3 standard library only. No GPU, no model downloads, no cloud credentials.

Where simplifications stop: real-world selection also considers quantisation format (INT4 vs FP16), driver/runtime compatibility, concurrent session limits, and NPU/GPU accelerator availability.

---

## 3. Specification & Contract

| Fixture | Min RAM | Max Context |
|:--------|--------:|------------:|
| Fixture A | 4.0 GB | 2048 tokens |
| Fixture B | 8.0 GB | 4096 tokens |

**Evaluation inputs:** RAM budget = **6.0 GB**, requested context = **1024 tokens**

| Step | Fixture A | Fixture B |
|:-----|:---------:|:---------:|
| RAM check (need ≤ budget) | ✅ 4.0 ≤ 6.0 | ❌ 8.0 > 6.0 |
| Context check (window ≥ requested) | ✅ 2048 ≥ 1024 | ✅ 4096 ≥ 1024 |
| **Decision** | **ADMITTED** | **EXCLUDED** |

**Published expected output:**
- `eligible_ids`: `['fixture-a']`
- `excluded_ids`: `['fixture-b']`
- Fixture B failure reason: `"RAM requirement (8.0 GB) exceeds budget (6.0 GB)"`

---

## 4. Regression Guard

`assert_regression()` locks in the exact published expected values.  Any change that alters the admission decision or failure reason text causes the test suite to exit non-zero immediately — guarding against silent drift.

---

## 5. Usage & Execution

### Run the worked-example demo
```bash
python3 Module02/applied-labs/r04-t027/example.py
```

**Expected output:**
```text
======================================================================
R04-T027: Model Manifest Selection — Worked Example with Checks
Teaching Mock: Synthetic fixtures, not official Phi benchmarks.
======================================================================

--- Step-by-Step Worked Explanation ---
Inputs: RAM budget = 6.0 GB, requested context = 1024 tokens, manifest size = 2 entries.

Evaluating 'fixture-a' (min_ram=4.0 GB, max_ctx=2048):
  PASS RAM   : model needs 4.0 GB <= budget 6.0 GB
  PASS CTX   : model window 2048 tokens >= requested 1024 tokens
  => ADMITTED

Evaluating 'fixture-b' (min_ram=8.0 GB, max_ctx=4096):
  FAIL RAM   : model needs 8.0 GB > budget 6.0 GB
  PASS CTX   : model window 4096 tokens >= requested 1024 tokens
  => EXCLUDED: RAM requirement (8.0 GB) exceeds budget (6.0 GB)

Result: admitted=['fixture-a'], excluded=['fixture-b']

--- Regression Check ---
PASS  Regression check: all outputs match published expected values.
```

### Run automated checks (12 tests)
```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t027 -p "test_*.py" -v
```
