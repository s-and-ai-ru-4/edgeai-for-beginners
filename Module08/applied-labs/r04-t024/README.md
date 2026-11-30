# Applied Lab R04-T024: Capability Negotiation — Invariant and State Trace

> **Lesson Reference:** [Module 08 - Session 2: OpenAI SDK Integration with Azure AI Foundry](../../02.AzureAIFoundryIntegration.md#applied-lab-r04-t024-capability-negotiation-invariant-and-state-trace)  
> **Student:** Naitik Das (2601010445)  
> **Task:** R04-T024 · 2 of 5  

---

## 1. Overview & Context

When building AI applications across multi-provider architectures (such as local Foundry and cloud Azure AI Foundry endpoints), clients and servers possess distinct sets of operational capabilities (e.g. tools, function calling, prompts, resources, embeddings, structured outputs).

Before dispatching operations, the runtime must negotiate mutual capabilities ($Client \cap Server$). Any attempt to invoke a capability that was not successfully negotiated must be intercepted and rejected **before dispatch**, preventing protocol errors, unexpected charges, or runtime exceptions.

---

## 2. Scope & Simplifications (Teaching Mock Disclaimer)

> [!IMPORTANT]
> **Educational Simulation Disclaimer:**
> The capabilities in this lab (`tools`, `resources`, `prompts`) are synthetic in-memory teaching fixtures. They illustrate protocol negotiation state machines and pre-dispatch feature gating without requiring active Azure subscriptions, Foundry Local daemons, model downloads, or physical hardware.
>
> - **Prerequisites:** Python 3 standard library only.
> - **No external dependencies:** No external network access or paid cloud services needed.

Where simplifications stop:
- In production systems, capability exchange occurs over HTTP handshake headers, WebSocket handshakes, or MCP capability declarations. Here, the lifecycle is evaluated through a clean, synchronous state machine.

---

## 3. Specification & Contract

### Capability Sets
- **Client Capabilities:** `{'tools', 'resources'}`
- **Server Capabilities:** `{'tools', 'prompts'}`
- **Negotiated Set:** $Client \cap Server = \text{\{'tools'\}}$

### Dispatch Behavior
1. **Invoking `'resources'`:** Rejected **before dispatch** because `'resources'` is not in the negotiated set `{'tools'}`. Dispatched calls count remains unchanged.
2. **Invoking `'tools'`:** Pre-dispatch validation passes, and the operation is dispatched to the server handler.

---

## 4. Invariant & State Trace Architecture

### Intermediate State Lifecycle
Each action appends an immutable `StateSnapshot` to `state_trace`:
```text
Step 1: [INITIALIZED]            Client: {resources, tools} | Server: {prompts, tools} | Negotiated: None
Step 2: [NEGOTIATED]             Negotiated = Client ∩ Server = {tools}
Step 3: [REJECTED]               Invoke 'resources' -> Rejected before dispatch (unnegotiated)
Step 4: [PRE_DISPATCH_VALIDATED] Invoke 'tools' -> Passed pre-dispatch validation
Step 5: [DISPATCHED]             'tools' dispatched to server handler (dispatched_count = 1)
```

### Formal Invariants
1. **Intersection Invariant:** At all points after negotiation, $Negotiated = Client \cap Server$.
2. **Pre-Dispatch Safety Invariant:** For every call $c$ in `dispatched_calls`, $c.capability \in Negotiated$. No unnegotiated request ever reaches execution.
3. **Trace Step Integrity:** Step numbers increment strictly by 1, and intermediate snapshot properties link monotonically to final outputs.

---

## 5. Usage & Execution

### Running the Example Demo
```bash
python3 Module08/applied-labs/r04-t024/example.py
```

**Expected Output:**
```text
======================================================================
R04-T024: Capability Negotiation - Invariant & State Trace Demo
Teaching Mock: Local synthetic simulation for Azure AI Foundry patterns.
======================================================================
Client Capabilities: ['resources', 'tools']
Server Capabilities: ['prompts', 'tools']

[*] Negotiated Capabilities: ['tools']
[*] Invoking 'resources': REJECTED - Capability 'resources' was not negotiated. Agreed capabilities: ['tools']
[*] Invoking 'tools': DISPATCHED - Executed mock handler for 'tools'
[*] Invariants Valid: True

--- Detailed Intermediate State Trace ---
Step 1 [INITIALIZED]: req=None | dispatched=0 | Session initialized with client and server capability declarations.
Step 2 [NEGOTIATED]: req=None | dispatched=0 | Negotiation complete. Mutually supported capabilities: ['tools']
Step 3 [REJECTED]: req=resources | dispatched=0 | Pre-dispatch rejection: Capability 'resources' was not negotiated. Agreed capabilities: ['tools']
Step 4 [PRE_DISPATCH_VALIDATED]: req=tools | dispatched=0 | Pre-dispatch check passed for capability 'tools'.
Step 5 [DISPATCHED]: req=tools | dispatched=1 | Successfully dispatched 'tools' to handler.
```

### Running Automated Checks
```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t024 -p "test_*.py" -v
```
All 6 test cases verify canonical negotiation, pre-dispatch rejection, state trace recording, formal invariant enforcement, boundary sets, and detection of deliberate faults.
