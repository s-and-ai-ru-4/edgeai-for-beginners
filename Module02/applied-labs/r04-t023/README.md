# Applied Lab R04-T023: Model Manifest Selection — Compare Two Approaches

> **Lesson Reference:** [Module 02 - Section 3: Gemma Family Fundamentals](../../03.GemmaFamily.md#applied-lab-r04-t023-synthetic-model-manifest-selection)  
> **Student:** Naitik Das (2601010445)  
> **Task:** R04-T023 · 1 of 5  

---

## 1. Overview & Context

In edge and constrained environments, deploying generative models from families like Gemma requires validating hardware requirements (RAM budget, device memory, and maximum context lengths) before attempting model loading.

This lab implements a bounded local selector that evaluates synthetic model manifest entries against explicit deployment constraints:
- Available **RAM budget** (in GB)
- Requested **context length** (in tokens)

It demonstrates how models are filtered and provides explicit diagnostics explaining why excluded models fail.

---

## 2. Scope & Simplifications (Teaching Mock Disclaimer)

> [!IMPORTANT]
> **Educational Mock Data:**
> The values used in this lab (`Fixture A` and `Fixture B`) are synthetic teaching fixtures designed to illustrate constraint-matching logic cleanly. They are **not** real-world claims or benchmarks about official Gemma models (such as Gemma 2B, 7B, 27B or Gemma 3/3n), nor do they reflect physical hardware execution behavior, quantization runtime overheads, or KV-cache memory scaling.
>
> - **Prerequisites:** Python 3 standard library only.
> - **No external dependencies:** No physical GPU, model weight downloads, or paid cloud APIs required.

Where simplifications stop:
- The mock checks static minimum RAM and context limits. Real-world edge deployments also evaluate dynamic KV-cache scaling, activation memory, quantization format (e.g. INT4 vs FP16), and compute accelerator (NPU/GPU/CPU) compatibility.

---

## 3. Specification & Contract

| Manifest Entry | Min RAM Required | Max Context Window |
| :--- | :--- | :--- |
| **Fixture A** (Mock) | 4.0 GB | 2048 tokens |
| **Fixture B** (Mock) | 8.0 GB | 4096 tokens |

### Canonical Evaluation Scenario:
- **Available RAM Budget:** `6.0 GB`
- **Requested Context Window:** `1024 tokens`
- **Expected Outcome:**
  - **Admits only Fixture A** (4.0 GB $\le$ 6.0 GB RAM and 2048 $\ge$ 1024 context).
  - **Excludes Fixture B** with reason: `RAM requirement (8.0 GB) exceeds budget (6.0 GB)`.

---

## 4. Comparison of Two Approaches

This lab implements and compares two distinct architectural approaches using identical inputs:

| Feature / Dimension | Approach 1: Direct Implementation (`select_eligible_direct`) | Approach 2: Independent Decision Table (`select_eligible_independent_table`) |
| :--- | :--- | :--- |
| **Evaluation Style** | Sequential imperative filtering with accumulator | Declarative boolean predicate evaluation / truth matrix |
| **Diagnostics** | Rich, human-readable explanatory failure messages | Compact boolean flags (`ram_satisfied`, `context_satisfied`) |
| **Verification Role** | Primary runtime selection engine | Independent reference calculation / test oracle |
| **Computational Footprint** | $O(N)$ with early-exit possibility | $O(N)$ orthogonal matrix transformation |
| **Consensus Check** | Verified equivalent via `compare_selection_approaches` | Verified equivalent via `compare_selection_approaches` |

---

## 5. Usage & Execution

### Running the Example Demo
```bash
python3 Module02/applied-labs/r04-t023/example.py
```

**Expected Output:**
```text
======================================================================
R04-T023: Synthetic Model Manifest Selection Demo
Teaching Mock: Values are synthetic fixtures, not hardware benchmarks.
======================================================================
Inputs: RAM Budget = 6.0 GB | Requested Context = 1024 tokens

Manifest Entries:
 - fixture-a: min_ram=4.0 GB, max_context=2048 tokens
 - fixture-b: min_ram=8.0 GB, max_context=4096 tokens

Running Comparison between Direct Implementation and Independent Decision Table...

Consensus Reached: True
Eligible Models: ['fixture-a']
Excluded Models: ['fixture-b']

Exclusion Diagnostics (Direct Approach):
 - [fixture-b] RAM requirement (8.0 GB) exceeds budget (6.0 GB)

Decision Matrix (Independent Table Approach):
 - [fixture-a] ram_ok=True, context_ok=True => eligible=True
 - [fixture-b] ram_ok=False, context_ok=True => eligible=False
```

### Running Automated Checks
```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t023 -p "test_*.py" -v
```

All 6 test cases verify canonical admission, exact boundary conditions (RAM 4.0 GB, context 2048 tokens), multi-failure reporting, dual-approach consensus, and detection of deliberate logic faults.
