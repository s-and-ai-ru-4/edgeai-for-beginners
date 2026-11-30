# Applied Lab R04-T046: Read-Only Installation Preflight Report

Extends [Module08/01.FoundryLocalSetup.md](../../01.FoundryLocalSetup.md) (*Session 1: Getting Started with Foundry Local*) with a strictly read-only environment preflight checker and worked input-to-output explanation.

## How This Illustrates the Lesson (and Scope Limits)

`Module08/01.FoundryLocalSetup.md` verifies `foundry` and Python tooling, then reads local configuration variables such as `MODEL`, `BASE_URL`, and `API_KEY`. This applied lab turns that setup checklist into a bounded, read-only preflight report before launching any chat client:

1. **Executable discovery** checks only the explicitly listed executables (`required_executables`) using a deterministic fixture map (`available_executables`) or an isolated `executable_search_path` (`shutil.which`).
2. **Configuration validation** checks only the explicitly listed fields (`required_config_fields`) for presence and non-blank values.
3. **Separate actionable failures** emit distinct failure categories and codes (`MISSING_EXECUTABLE` vs. `MISSING_CONFIG_FIELD`).
4. **Secret redaction** replaces sensitive configuration values (explicit `secret_fields` or keys containing `KEY`, `TOKEN`, `SECRET`, `PASSWORD`, or `CREDENTIAL`) with `<REDACTED>` so raw secrets are never printed.

### Where Simplifications Stop (Explicit Simulation Boundaries)
- **Strictly read-only**: does **not** invoke installers (`winget`, `brew`, `pip`), download models, mutate environment variables, or contact `localhost:8000` or Azure endpoints.
- **Simulated host inventory in the worked fixture**: `available_executables` supplies deterministic mock paths (`/mock/bin/foundry`, `/mock/bin/python3`) so checks behave identically on every machine without assuming Foundry Local is installed.
- Makes no claim about real Foundry Local runtime performance, hardware acceleration, or cloud services.

## Prerequisites

- Python 3 standard library only (`python3`) and a local repository checkout.

## Worked Input-to-Output Explanation

### Exact Invocation

```bash
python3 Module08/applied-labs/r04-t046/example.py --worked
```

### Worked Input Fixture

<!-- worked-input-start -->
```json
{
  "required_executables": [
    "foundry",
    "python"
  ],
  "available_executables": {
    "foundry": "/mock/bin/foundry",
    "python": "/mock/bin/python3"
  },
  "required_config_fields": [
    "MODEL",
    "BASE_URL",
    "API_KEY"
  ],
  "secret_fields": [
    "API_KEY",
    "AZURE_OPENAI_API_KEY"
  ],
  "config": {
    "MODEL": "phi-4-mini",
    "BASE_URL": "http://localhost:8000",
    "API_KEY": "canary-secret-value-9482"
  }
}
```
<!-- worked-input-end -->

### Step-by-Step Walkthrough

1. **Executable checks**:
   - `"foundry"` resolves in `available_executables` to `"/mock/bin/foundry"` -> `found: true`.
   - `"python"` resolves in `available_executables` to `"/mock/bin/python3"` -> `found: true`.
2. **Configuration checks**:
   - `"MODEL"` is present and not sensitive -> `"value": "phi-4-mini"`.
   - `"BASE_URL"` is present and not sensitive -> `"value": "http://localhost:8000"`.
   - `"API_KEY"` is present and matches `secret_fields` / `"KEY"` marker -> `"sensitive": true`, `"value": "<REDACTED>"`. The raw secret `"canary-secret-value-9482"` is never printed.
3. **Final verdict**:
   - `missing_executables` and `missing_config_fields` are both empty -> `"status": "ok"`, process exits with `0`.

### Expected Output

<!-- worked-output-start -->
```json
{
  "status": "ok",
  "read_only": true,
  "install_attempted": false,
  "network_contacted": false,
  "executables": [
    {
      "name": "foundry",
      "found": true,
      "location": "/mock/bin/foundry"
    },
    {
      "name": "python",
      "found": true,
      "location": "/mock/bin/python3"
    }
  ],
  "config_fields": [
    {
      "name": "MODEL",
      "present": true,
      "sensitive": false,
      "value": "phi-4-mini"
    },
    {
      "name": "BASE_URL",
      "present": true,
      "sensitive": false,
      "value": "http://localhost:8000"
    },
    {
      "name": "API_KEY",
      "present": true,
      "sensitive": true,
      "value": "<REDACTED>"
    }
  ],
  "missing_executables": [],
  "missing_config_fields": [],
  "failures": []
}
```
<!-- worked-output-end -->

## Failure Cases (Exit Code `2`)

- **Missing executable** (for example `"foundry"` absent): appends `{"category": "missing_executable", "code": "MISSING_EXECUTABLE", "target": "foundry", ...}` and exits `2`.
- **Absent or blank config field** (for example `"BASE_URL"` omitted or `""`): appends `{"category": "missing_config_field", "code": "MISSING_CONFIG_FIELD", "target": "BASE_URL", ...}` and exits `2`.
- **Combined failure**: reports both `missing_executable` and `missing_config_field` entries together while still redacting any present secrets.

## Automated Check

```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t046 -p "test_*.py" -v
```
