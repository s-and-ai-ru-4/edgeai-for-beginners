# Phi Model Manifest Selection: Scenario Assessment with Applied Questions

This applied lab extends **Section 1: Microsoft Phi Model Family Fundamentals** in [Module02/01.PhiFamily.md](../../01.PhiFamily.md). It implements declarative resource filtering for synthetic Phi model manifests and presents three applied scenario questions with factual rationales and executable regression checks.

This is a **teaching fixture**:
- Values are invented teaching fixtures designed to illustrate memory budget and context window gating.
- Makes no factual claims regarding physical hardware acceleration, NPU TOPS, cloud services, or real Phi model runtime accuracy.
- Requires only the Python 3 standard library and local checkout.

## Contract & Core Selection Fixture

Given synthetic candidate models:
- **Fixture-A**: Required RAM = 4 GB, Max Context Window = 2048
- **Fixture-B**: Required RAM = 8 GB, Max Context Window = 4096

Under a local system budget of **RAM = 6.0 GB** and requested prompt **Context = 1024 tokens**:
- **Fixture-A is admitted** (4 GB <= 6.0 GB and 2048 >= 1024).
- **Fixture-B is excluded** (8 GB > 6.0 GB budget, exceeding capacity by 2.0 GB).

## Three Applied Scenario Assessment Questions

### 1. Predict an Output
- **Question:** Under RAM budget 6.0 GB and requested context 1024 tokens, which models are admitted and what reasons are recorded for excluded models?
- **Answer:** Admitted: `["Fixture-A"]`. Excluded: `["Fixture-B"]` with reason `"Required RAM (8 GB) exceeds budget (6.0 GB)"`.
- **Rationale:** Fixture-A satisfies both constraints. Fixture-B satisfies the context window requirement but fails the memory constraint.
- **Executable Check:** `test_question_1_predict_output` in `test_example.py`.

### 2. Diagnose a Failure
- **Question:** When a client requests a context window of 4096 tokens under a 6.0 GB RAM budget, why do both models fail?
- **Answer:** Fixture-A fails on context capacity (2048 < 4096), while Fixture-B fails on RAM allocation (8 GB > 6.0 GB).
- **Rationale:** The evaluation pipeline checks both axes independently. Each model fails for an orthogonal constraint, preventing any candidate from being admitted.
- **Executable Check:** `test_question_2_diagnose_failure` in `test_example.py`.

### 3. Choose a Boundary Policy
- **Question:** If a candidate model's required RAM exactly matches the budget floor (e.g. 4.0 GB required with a 4.0 GB budget), should the policy admit or reject it?
- **Answer:** The policy admits the model under inclusive equality (`required_ram <= ram_budget`).
- **Rationale:** Strict inequality (`<`) would create artificial margin waste, rejecting models that fit within hardware limits. Inclusive boundary equality cleanly admits Fixture-A at 4.0 GB RAM.
- **Executable Check:** `test_question_3_choose_boundary_policy` in `test_example.py`.

## Running the Examples

Run all commands from the repository root:

### 1. Standard Manifest Selection
```bash
python3 Module02/applied-labs/r04-t060/example.py --ram-budget 6.0 --context 1024
```

**Expected JSON Output (Exit Code 0):**
```json
{
  "ram_budget_gb": 6.0,
  "requested_context": 1024,
  "total_evaluated": 2,
  "admitted_count": 1,
  "excluded_count": 1,
  "admitted_models": [
    {
      "name": "Fixture-A",
      "family": "Phi-Synthetic-Small",
      "description": "Synthetic small Phi-style teaching fixture",
      "required_ram_gb": 4,
      "max_context_window": 2048
    }
  ],
  "excluded_models": [
    {
      "name": "Fixture-B",
      "reasons": [
        "Required RAM (8 GB) exceeds budget (6.0 GB)"
      ],
      "model": {
        "name": "Fixture-B",
        "family": "Phi-Synthetic-Medium",
        "description": "Synthetic medium Phi-style teaching fixture",
        "required_ram_gb": 8,
        "max_context_window": 4096
      }
    }
  ]
}
```

### 2. Display Applied Questions
```bash
python3 Module02/applied-labs/r04-t060/example.py --questions
```

## Running Automated Checks

Run the automated test suite from the repository root:

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t060 -p "test_*.py" -v
```
