# Capability Negotiation & Controlled Evaluation Experiment

This applied lab extends **AI Agents and Small Language Models: A Comprehensive Guide** in [Module06/01.IntroduceAgent.md](../../01.IntroduceAgent.md). It implements capability negotiation between an AI agent client and an environment/server runtime, strictly enforcing pre-dispatch isolation gating.

This is a **teaching fixture**:
- Operates on declarative capability identifiers without network protocols or external dependencies.
- Demonstrates set-intersection negotiation: client `{tools, resources}` and server `{tools, prompts}` negotiate `{tools}`.
- Invocations for unnegotiated capabilities (such as `resources` or `prompts`) are rejected before execution dispatch.
- Conducts a controlled evaluation comparing three configurations and analyzing expressiveness vs. isolation trade-offs.
- Requires only the Python 3 standard library and a local checkout.

## Contract & Pre-Dispatch Isolation

When client and server establish an agent session:
1. Client advertises: `{"tools", "resources"}`
2. Server advertises: `{"tools", "prompts"}`
3. Negotiated capability set: `{"tools"}`
4. Pre-dispatch enforcement:
   - Invocation `tools`: **Dispatched** (exit code 0).
   - Invocation `resources`: **Rejected** prior to dispatch (exit code 2).

## Controlled Evaluation Experiment

The lab evaluates three controlled configurations across synthetic workloads:

| Configuration | Client Capabilities | Server Capabilities | Negotiated Set | Tested Invocations | Dispatched | Rejected | Gating Precision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Config 1: Minimal Homogeneous** | `tools` | `tools` | `tools` (1) | `tools`, `resources`, `prompts` | 1 | 2 | 100% |
| **Config 2: Canonical Heterogeneous** | `tools`, `resources` | `tools`, `prompts` | `tools` (1) | `tools`, `resources`, `prompts` | 1 | 2 | 100% |
| **Config 3: Extended Multi-Capability** | `tools`, `resources`, `prompts`, `logging` | `tools`, `resources`, `prompts`, `context` | `tools`, `resources`, `prompts` (3) | `tools`, `resources`, `prompts`, `logging`, `context`, `auth` | 3 | 3 | 100% |

### Trade-Off Analysis
Expanding the negotiated set increases agent flexibility (Config 3 allows 3 capabilities vs Config 1/2's 1 capability) while maintaining 100% pre-dispatch isolation of non-shared capabilities. Pre-dispatch validation overhead remains negligible (< 10 microseconds) across all synthetic sizes.

## Running the Examples

Run all commands from the repository root:

### 1. Negotiated Invocation (`tools` -> Pass)
```bash
python3 Module06/applied-labs/r04-t059/example.py \
  --client-caps tools resources \
  --server-caps tools prompts \
  --call tools
```

**Expected JSON Output (Exit Code 0):**
```json
{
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
  "invocation_attempt": {
    "status": "dispatched",
    "capability": "tools",
    "dispatched": true,
    "result": "Dispatched 'tools' execution successfully.",
    "payload": {}
  }
}
```

### 2. Unnegotiated Invocation (`resources` -> Pre-dispatch Rejection)
```bash
python3 Module06/applied-labs/r04-t059/example.py \
  --client-caps tools resources \
  --server-caps tools prompts \
  --call resources
```

**Expected JSON Output (Exit Code 2):**
```json
{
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
  "invocation_attempt": {
    "status": "rejected",
    "capability": "resources",
    "dispatched": false,
    "error": "Capability 'resources' was not negotiated. Active negotiated capabilities: ['tools']."
  }
}
```

### 3. Run Controlled Evaluation Experiment
```bash
python3 Module06/applied-labs/r04-t059/example.py --experiment
```

## Running Automated Checks

Run the automated test suite from the repository root:

```bash
python3 -m unittest discover -s Module06/applied-labs/r04-t059 -p "test_*.py" -v
```
