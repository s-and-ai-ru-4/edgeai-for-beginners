# Model Manifest Selection: Worked Example with Checks

This applied lab extends **Section 3: Gemma Family Fundamentals** in [Module02/03.GemmaFamily.md](../../03.GemmaFamily.md). It demonstrates resource-budgeted model manifest filtering using local synthetic fixtures.

The implementation is a bounded **teaching fixture**:
- Values for RAM requirements and context windows are invented synthetic fixtures designed to illustrate constraint evaluation logic.
- They make no factual claims about named real models, device hardware accelerators, or inference latency.
- It requires only the Python 3 standard library and local checkout.

## Contract & Worked Input-to-Output Explanation

### Synthetic Candidates
1. **Fixture-A**: Required RAM = 4 GB, Max Context Window = 2048
2. **Fixture-B**: Required RAM = 8 GB, Max Context Window = 4096

### Input Constraints
- **RAM Budget**: `6.0 GB`
- **Requested Context**: `1024` tokens

### Step-by-Step Evaluation
1. **Fixture-A Evaluation**:
   - RAM check: `4 GB <= 6.0 GB` -> **PASS**
   - Context check: `2048 >= 1024` -> **PASS**
   - Result: **Admitted**
2. **Fixture-B Evaluation**:
   - RAM check: `8 GB <= 6.0 GB` -> **FAIL** (exceeds budget by 2.0 GB)
   - Context check: `4096 >= 1024` -> **PASS**
   - Result: **Excluded** (Reason: *Required RAM (8 GB) exceeds budget (6.0 GB)*)

### Final Output Summary
- **Admitted**: `["Fixture-A"]` (Count: 1)
- **Excluded**: `["Fixture-B"]` (Count: 1)

## Running the Example

Prerequisites: Python 3 standard library. Run from the repository root:

```bash
python3 Module02/applied-labs/r04-t057/example.py --ram-budget 6.0 --context 1024
```

**Expected JSON Output:**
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
      "description": "Synthetic small Gemma-style teaching fixture",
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
        "description": "Synthetic medium Gemma-style teaching fixture",
        "required_ram_gb": 8,
        "max_context_window": 4096
      }
    }
  ],
  "evaluations": [
    {
      "name": "Fixture-A",
      "status": "admitted",
      "required_ram_gb": 4,
      "max_context_window": 2048,
      "exclusion_reasons": []
    },
    {
      "name": "Fixture-B",
      "status": "excluded",
      "required_ram_gb": 8,
      "max_context_window": 4096,
      "exclusion_reasons": [
        "Required RAM (8 GB) exceeds budget (6.0 GB)"
      ]
    }
  ],
  "worked_explanation": "Input constraints: RAM budget = 6.0 GB, requested context = 1024.\nEvaluating 2 synthetic model candidate(s):\n- Fixture-A: Admitted (RAM 4GB <= 6.0GB, context 2048 >= 1024).\n- Fixture-B: Excluded. Reason: Required RAM (8 GB) exceeds budget (6.0 GB).\nOutcome: 1 admitted (['Fixture-A']), 1 excluded."
}
```

To display the worked explanation text directly above the JSON:
```bash
python3 Module02/applied-labs/r04-t057/example.py --ram-budget 6.0 --context 1024 --explain
```

## Running Regression Tests

Run the automated test suite from the repository root:

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t057 -p "test_*.py" -v
```
