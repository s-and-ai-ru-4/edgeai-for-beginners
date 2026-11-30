# Applied Lab R04-T026: Trainable-Parameter Accounting — Refactor the Teaching Example

> **Lesson Reference:** [Module 05 - Section 3: Fine-Tuning - Customizing Models for Specific Tasks](../../03.SLMOps-Finetuing.md#applied-lab-r04-t026-trainable-parameter-accounting-refactored-teaching-example)  
> **Student:** Naitik Das (2601010445)  
> **Task:** R04-T026 · 4 of 5  

---

## 1. Overview & Context

When fine-tuning small language models (SLMs) with techniques like parameter freezing, LoRA, or QLoRA, practitioners must accurately track the ratio of **frozen** versus **trainable** parameters. 

A frequent configuration mistake in fine-tuning tools (such as Microsoft Olive or Hugging Face PEFT) occurs when layer prefix freeze rules contain typos (e.g., specifying `decoder` when the architecture only has `encoder` and `head`). Without explicit validation, typos go unnoticed, resulting in unintended parameters remaining trainable and exhausting device VRAM.

This lab implements parameter counting from a named parameter manifest, enforces prefix-based freezing, and reports unmatched freeze prefixes. It refactors a monolithic baseline by extracting a dedicated `PrefixFreezeMatcher` responsibility while mathematically proving 100% before/after equivalence.

---

## 2. Scope & Simplifications (Teaching Mock Disclaimer)

> [!IMPORTANT]
> **Educational Mock Disclaimer:**
> The parameter names and counts in this lab (`encoder: 100`, `head: 20`) are synthetic teaching fixtures designed to illustrate parameter accounting algorithms and refactoring patterns cleanly.
>
> - **Prerequisites:** Python 3 standard library only.
> - **No external dependencies:** No model weight downloads, PyTorch/CUDA installations, or GPU hardware required.

Where simplifications stop:
- Real-world frameworks (like PyTorch `nn.Module.named_parameters()`) inspect tensor metadata and `requires_grad` flags. Here, parameter accounting is performed cleanly over structured manifest objects.

---

## 3. Specification & Contract

### Canonical Fixture
- **Named Parameters:**
  - `encoder`: 100 parameters
  - `head`: 20 parameters
- **Freeze Rules:** `['encoder']`
- **Expected Outcome:**
  - `total_parameters`: 120
  - `trainable_parameters`: 20
  - `frozen_parameters`: 100
  - `unmatched_prefixes`: `[]`

### Unmatched Prefix Detection
- When freeze rules include non-existent prefixes (e.g. `['encoder', 'decoder']`), the unused prefix (`'decoder'`) is captured in `unmatched_prefixes`.

---

## 4. Refactoring Architecture & Equivalence

### Monolithic Baseline vs Refactored Design

1. **Baseline (`baseline_parameter_accounting`):**
   A monolithic loop that simultaneously evaluates prefixes, tracks matched rules, calculates totals, and formats results.
2. **Extracted Responsibility (`PrefixFreezeMatcher`):**
   Encapsulates the single responsibility of evaluating parameter names against prefix patterns and tracking which prefix rules were successfully matched versus unmatched.
3. **Refactored Engine (`ParameterAccountingEngine`):**
   Consumes `PrefixFreezeMatcher` to perform clean, decoupled parameter accounting.

### Before/After Equivalence
The test suite executes both implementations across identical inputs and asserts identical outputs across all fields:
$$Baseline(manifest, prefixes) \equiv Refactored(manifest, prefixes)$$

---

## 5. Usage & Execution

### Running the Example Demo
```bash
python3 Module05/applied-labs/r04-t026/example.py
```

**Expected Output:**
```text
======================================================================
R04-T026: Trainable-Parameter Accounting — Refactoring Demo
Teaching Mock: Local parameter accounting without model weight downloads.
======================================================================
--- Scenario 1: Canonical Contract (encoder frozen) ---
Manifest: ['encoder:100', 'head:20']
Freeze Prefixes: ['encoder']
Total Parameters:     120
Trainable Parameters: 20
Frozen Parameters:    100
Unmatched Prefixes:   []
Before/After Equivalence: True

--- Scenario 2: Unmatched Freeze Prefix Detection ---
Freeze Prefixes: ['encoder', 'decoder']
Total Parameters:     120
Trainable Parameters: 20
Unmatched Prefixes:   ['decoder'] (Correctly reported!)
Before/After Equivalence: True
```

### Running Automated Checks
```bash
python3 -m unittest discover -s Module05/applied-labs/r04-t026 -p "test_*.py" -v
```
All 6 test cases verify canonical accounting, unmatched prefix reporting, before/after refactoring equivalence, component unit behavior, boundary sets, and fault detection.
