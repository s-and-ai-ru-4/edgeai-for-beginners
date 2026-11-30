# Applied Lab R04-T045: Capability Negotiation and Pre-Dispatch Gating

Extends [Module08/04.CuttingEdgeModels.md](../../04.CuttingEdgeModels.md) (*Session 4: Building Production Chat Applications with Chainlit*) with a bounded, standard-library-only local simulation of capability discovery, intersection, and pre-dispatch feature gating.

## How This Illustrates the Lesson (and Scope Limits)

In `Module08/04.CuttingEdgeModels.md`, the chat application architecture separates the UI client from the Python backend and inference runtime, and uses explicit gating patterns (such as checking WebGPU support before opening an `InferenceSession`). In practice, chat clients and tool/model servers must agree on a shared capability set before dispatching calls.

This applied lab models that contract locally:
- **Client capability set:** `{"tools", "resources"}`
- **Server capability set:** `{"tools", "prompts"}`
- **Negotiated intersection:** `{"tools"}` (`client_capabilities & server_capabilities`)
- **Pre-dispatch gating:** Invoking `"tools"` is allowed and reaches the mock dispatcher once; invoking `"resources"` (client-only) or `"prompts"` (server-only) is rejected **before** the dispatcher is ever called.

### Where Simplifications Stop (Explicit Simulation Boundaries)
- All capability sets and handler calls are **in-memory local fixtures and a mock dispatcher** (`_default_mock_dispatcher`).
- No Chainlit WebSocket server, Foundry Local service, OpenAI SDK HTTP request, model download, GPU, or real MCP JSON-RPC transport is used.
- No claims are made about real hardware, cloud services, or trained-model performance.

## Refactoring Focus: Baseline vs. Extracted Responsibility

1. **Baseline (`invoke_session_baseline`)**: Validates inputs, computes `client_set & server_set`, gates the requested capability, and calls the dispatcher in a single function.
2. **Extracted Responsibility (`CapabilityNegotiator` + `SessionDispatcher`)**: Extracts capability normalization, intersection, and `authorize(capability)` into `CapabilityNegotiator`, leaving `SessionDispatcher` responsible only for pre-dispatch check enforcement and handler invocation.
3. **Before/After Equivalence (`verify_before_after_equivalence`)**: Runs both implementations with independent spy dispatchers across 7 normal, boundary, and failure fixtures and asserts identical JSON envelopes and identical dispatch call logs.

## Prerequisites

- Python 3 standard library only (`python3`) and a local repository checkout.

## Exact Invocations and Expected Outputs

### 1. Run the full equivalence verification suite (exit code `0`)

```bash
python3 Module08/applied-labs/r04-t045/example.py --verify-equivalence
```

Expected summary fields:
- `"all_equivalent": true`
- `"scenario_count": 7`
- `"passed_count": 7`

### 2. Invoke the negotiated capability `"tools"` (exit code `0`)

```bash
python3 Module08/applied-labs/r04-t045/example.py --call tools
```

Expected behavior:
- Both `baseline` and `refactored` return `"status": "ok"`, `"dispatched": true`, `"negotiated_capabilities": ["tools"]`, and `"equivalent": true`.

### 3. Invoke the unnegotiated capability `"resources"` (rejected before dispatch, exit code `2`)

```bash
python3 Module08/applied-labs/r04-t045/example.py --call resources
```

Expected output:

```json
{
  "equivalent": true,
  "baseline": {
    "status": "rejected",
    "dispatched": false,
    "requested_capability": "resources",
    "client_capabilities": [
      "resources",
      "tools"
    ],
    "server_capabilities": [
      "prompts",
      "tools"
    ],
    "negotiated_capabilities": [
      "tools"
    ],
    "error_code": "CAPABILITY_NOT_NEGOTIATED",
    "reason": "Capability 'resources' was not negotiated (negotiated=['tools']).",
    "result": null
  },
  "refactored": {
    "status": "rejected",
    "dispatched": false,
    "requested_capability": "resources",
    "client_capabilities": [
      "resources",
      "tools"
    ],
    "server_capabilities": [
      "prompts",
      "tools"
    ],
    "negotiated_capabilities": [
      "tools"
    ],
    "error_code": "CAPABILITY_NOT_NEGOTIATED",
    "reason": "Capability 'resources' was not negotiated (negotiated=['tools']).",
    "result": null
  }
}
```

### 4. Automated test check (non-zero exit on failure)

```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t045 -p "test_*.py" -v
```
