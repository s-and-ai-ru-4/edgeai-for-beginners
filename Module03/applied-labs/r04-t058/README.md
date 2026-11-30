# Local Environment Preflight: Invariant and State Trace

This applied lab extends **Section 2: Local Environment Deployment - Privacy-First Solutions** in [Module03/02.DeployingSLMinLocalEnv.md](../../02.DeployingSLMinLocalEnv.md). It implements a read-only local preflight pipeline that logs intermediate execution states at each step and asserts a formal invariant linking the intermediate state trace to the final decision.

This is a **teaching fixture**:
- Evaluates system PATH and local configuration declarations without downloading models, installing dependencies, or contacting remote services.
- Sensitive credentials (`api_key`, `token`, `password`) are automatically redacted (`***REDACTED***`).
- Evaluates steps sequentially and logs a structured state trace.
- Formally checks the invariant linking intermediate states to the final outcome.
- Requires only the Python 3 standard library and a local checkout.

## State Trace & Invariant Contract

The preflight executes three sequential stages:
1. **Step 1 (`missing_executable`)**: PATH binary discovery.
2. **Step 2 (`missing_config_field`)**: Configuration field completeness verification.
3. **Step 3 (`secret_sanitization`)**: Credential scrubbing and leak prevention.

### Formal Invariant
$$\text{final\_status} = \text{"pass"} \iff \forall s \in \text{state\_trace}, \; s.\text{status} = \text{"pass"}$$
If any step $s$ has $s.\text{status} = \text{"fail"}$, $\text{final\_status} = \text{"failure"}$, and $\text{failure\_type}$ matches the first failing step's identifier.

## Running the Examples

Run from the repository root:

### 1. Passing Complete Fixture

```bash
python3 Module03/applied-labs/r04-t058/example.py \
  --config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080, "api_key": "secret_token_123"}' \
  --required-execs python3 \
  --required-fields model_path runtime_port
```

**Expected JSON Output (Exit Code 0):**
```json
{
  "status": "pass",
  "message": "All pipeline preflight checks passed.",
  "state_trace": [
    {
      "step_index": 1,
      "step_name": "missing_executable",
      "description": "System PATH executable validation",
      "status": "pass",
      "missing": [],
      "verified": [
        "python3"
      ],
      "error_message": null
    },
    {
      "step_index": 2,
      "step_name": "missing_config_field",
      "description": "Local configuration fields validation",
      "status": "pass",
      "missing_fields": [],
      "verified_fields": [
        "model_path",
        "runtime_port"
      ],
      "error_message": null
    },
    {
      "step_index": 3,
      "step_name": "secret_sanitization",
      "description": "Redaction of sensitive credentials and tokens",
      "status": "pass",
      "redactions_applied": 1,
      "raw_secrets_exposed": 0,
      "error_message": null
    }
  ],
  "sanitized_config": {
    "model_path": "./models/phi4-mini.gguf",
    "runtime_port": 8080,
    "api_key": "***REDACTED***"
  },
  "invariant_verification": {
    "holds": true,
    "detail": "Invariant verified: state trace strictly satisfies contract"
  }
}
```

### 2. Missing Executable Failure

```bash
python3 Module03/applied-labs/r04-t058/example.py \
  --config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080}' \
  --required-execs missing_tool \
  --required-fields model_path runtime_port
```

**Expected Output (Exit Code 2):**
```json
{
  "status": "failure",
  "failure_type": "missing_executable",
  "message": "Required executable(s) missing from PATH: ['missing_tool']. Action: install or update PATH.",
  "state_trace": [
    {
      "step_index": 1,
      "step_name": "missing_executable",
      "status": "fail",
      "missing": [
        "missing_tool"
      ]
    }
  ],
  "invariant_verification": {
    "holds": true,
    "detail": "Invariant verified: state trace strictly satisfies contract"
  }
}
```

## Running Unit & Invariant Tests

Run the test suite from the repository root:

```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t058 -p "test_*.py" -v
```
