# Local Environment Preflight: Failure and Recovery Example

This applied lab extends **Section 2: Local Environment Deployment - Privacy-First Solutions** in [Module03/02.DeployingSLMinLocalEnv.md](../../02.DeployingSLMinLocalEnv.md). It implements a read-only environment preflight checker that validates required system executables and local configuration fields before launching local Small Language Model runtimes.

The preflight acts strictly as a **teaching approximation**:
- It validates environment declarations and system PATH availability without installing software or contacting network services.
- Secret values (tokens, API keys, passwords) are automatically redacted and never output or logged.
- Missing executables and absent configuration fields produce separate, actionable error diagnostics.
- An invalid/missing-data scenario is exercised to demonstrate diagnosis and subsequent clean recovery upon receiving valid input.
- It requires only the Python 3 standard library and does not require GPU hardware, paid cloud providers, or model downloads.

## Prerequisites

- Python 3.9+ (standard library only: `json`, `shutil`, `argparse`, `unittest`)
- Local checkout of the repository

## Running the Examples

All commands are executed from the repository root.

### 1. Complete Fixture (Pass)

When all required executables and configuration fields are present:

```bash
python3 Module03/applied-labs/r04-t056/example.py \
  --config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080, "api_key": "sk-secret-12345"}' \
  --required-execs python3 \
  --required-fields model_path runtime_port
```

**Expected Output (Exit Code 0):**
```json
{
  "status": "pass",
  "message": "All required executables and configuration fields are verified.",
  "verified_executables": [
    "python3"
  ],
  "verified_fields": [
    "model_path",
    "runtime_port"
  ],
  "config": {
    "model_path": "./models/phi4-mini.gguf",
    "runtime_port": 8080,
    "api_key": "***REDACTED***"
  }
}
```

Notice that `api_key` is redacted to `***REDACTED***`.

### 2. Missing Executable (Actionable Failure)

When a required binary is missing from PATH:

```bash
python3 Module03/applied-labs/r04-t056/example.py \
  --config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080}' \
  --required-execs missing_runtime_binary \
  --required-fields model_path runtime_port
```

**Expected Output (Exit Code 2):**
```json
{
  "status": "failure",
  "failure_type": "missing_executable",
  "message": "Required executable(s) missing from PATH: ['missing_runtime_binary']. Action: install required software or update PATH.",
  "missing_executables": [
    "missing_runtime_binary"
  ],
  "checked_executables": [
    "missing_runtime_binary"
  ],
  "config": {
    "model_path": "./models/phi4-mini.gguf",
    "runtime_port": 8080
  }
}
```

### 3. Absent Configuration Field (Actionable Failure)

When a required configuration field (e.g., `model_path`) is missing:

```bash
python3 Module03/applied-labs/r04-t056/example.py \
  --config '{"runtime_port": 8080}' \
  --required-execs python3 \
  --required-fields model_path runtime_port
```

**Expected Output (Exit Code 2):**
```json
{
  "status": "failure",
  "failure_type": "missing_config_field",
  "message": "Required configuration field(s) missing or empty: ['model_path']. Action: supply missing keys in configuration.",
  "missing_fields": [
    "model_path"
  ],
  "checked_fields": [
    "model_path",
    "runtime_port"
  ],
  "config": {
    "runtime_port": 8080
  }
}
```

### 4. Failure and Recovery Demonstration

To observe the full failure-to-recovery flow in a single invocation:

```bash
python3 Module03/applied-labs/r04-t056/example.py --demo-recovery
```

**Output:**
```json
{
  "scenario": "failure_and_recovery_demonstration",
  "initial_attempt": {
    "result": {
      "status": "failure",
      "failure_type": "missing_config_field",
      "message": "Required configuration field(s) missing or empty: ['model_path']. Action: supply missing keys in configuration.",
      "missing_fields": [
        "model_path"
      ],
      "checked_fields": [
        "model_path",
        "runtime_port"
      ],
      "config": {
        "runtime_port": 8080,
        "auth_token": "***REDACTED***"
      }
    },
    "diagnosed_error": "Required configuration field(s) missing or empty: ['model_path']. Action: supply missing keys in configuration."
  },
  "recovery_attempt": {
    "result": {
      "status": "pass",
      "message": "All required executables and configuration fields are verified.",
      "verified_executables": [
        "python3"
      ],
      "verified_fields": [
        "model_path",
        "runtime_port"
      ],
      "config": {
        "model_path": "./models/phi4-mini.gguf",
        "runtime_port": 8080,
        "auth_token": "***REDACTED***"
      }
    },
    "recovered": true
  }
}
```

## Running Unit Tests

Run the automated test suite from the repository root:

```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t056 -p "test_*.py" -v
```
