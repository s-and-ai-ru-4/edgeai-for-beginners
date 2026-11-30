# Applied Lab R04-T025: Capability Negotiation — Offline Service Adapter

> **Lesson Reference:** [Module 08 - Session 4: Building Production Chat Applications with Chainlit](../../04.CuttingEdgeModels.md#applied-lab-r04-t025-capability-negotiation-offline-service-adapter)  
> **Student:** Naitik Das (2601010445)  
> **Task:** R04-T025 · 3 of 5  

---

## 1. Overview & Context

In production chat architectures (such as Chainlit communicating with Foundry Local or Azure AI backends), the application client and backend services must agree on supported capabilities (such as tools, resources, and prompt templates) before dispatching user operations.

This lab isolates the external service dependency behind a callable interface (`CapabilityServiceAdapter`) and provides a deterministic local implementation (`OfflineCapabilityServiceAdapter`) to verify capability negotiation and pre-dispatch feature gating offline.

---

## 2. Scope & Real-Service Limitations (Teaching Mock Disclaimer)

> [!IMPORTANT]
> **Educational Simulation Disclaimer:**
> The capabilities in this lab (`tools`, `resources`, `prompts`) are synthetic in-memory teaching fixtures. They illustrate adapter abstractions and client-side gating without requiring live Chainlit UI servers, Azure OpenAI API subscriptions, or downloaded model weights.
>
> - **Prerequisites:** Python 3 standard library only.
> - **No external dependencies:** No physical GPU, network connection, or cloud credentials required.

### Real-Service Behaviors This Mock Does NOT Establish
1. **Network Transport Dynamics:** Zero network latency, no HTTP/gRPC serialization overhead, no packet loss, socket timeouts, or retry backoff policies.
2. **Authentication & Authorization:** No OAuth2 bearer token acquisition, API key renewal, or Azure RBAC role checks.
3. **Dynamic Capability Discovery:** Server capabilities are static fixtures and do not change or deprecate dynamically mid-session.
4. **Live Model Inference & Streaming:** No LLM token generation, WebSocket chunk streaming, or GPU memory management.

---

## 3. Specification & Contract

### Capability Sets
- **Client Capabilities:** `{'tools', 'resources'}`
- **Server Capabilities (via Adapter):** `{'tools', 'prompts'}`
- **Negotiated Set:** $Client \cap Server = \text{\{'tools'\}}$

### Dispatch Verification
1. **Invoking `'resources'`:** Intercepted and **rejected before dispatch** because `'resources'` was not negotiated. The adapter's `execute_capability` method is never called.
2. **Invoking `'tools'`:** Passes pre-dispatch validation and is forwarded to `adapter.execute_capability()`, producing a deterministic execution record.

---

## 4. Adapter Architecture

```
+-------------------------------------------------------------+
|                NegotiatedCapabilityClient                   |
|  - client_capabilities: {'tools', 'resources'}              |
|  - negotiated_capabilities: {'tools'}                       |
+------------------------------+------------------------------+
                               |
                   Pre-Dispatch Gating Check
                               |
                [Is capability in negotiated?]
                 /                          \
              (NO)                          (YES)
               /                              \
   +-----------------------+      +---------------------------+
   |   REJECTED Locally    |      |  CapabilityServiceAdapter |
   |  (Adapter NOT called) |      |   .execute_capability()   |
   +-----------------------+      +-------------+-------------+
                                                |
                                  +-------------v-------------+
                                  | OfflineServiceAdapter     |
                                  | (Deterministic Mock)      |
                                  +---------------------------+
```

---

## 5. Usage & Execution

### Running the Example Demo
```bash
python3 Module08/applied-labs/r04-t025/example.py
```

**Expected Output:**
```text
======================================================================
R04-T025: Capability Negotiation - Offline Service Adapter Demo
Teaching Mock: Deterministic local adapter for Chainlit / Foundry patterns.
======================================================================
Client Capabilities: ['resources', 'tools']
Server Capabilities: ['prompts', 'tools']

[*] Negotiated Capabilities: ['tools']
[*] Invoking 'resources': REJECTED
    Reason: Capability 'resources' was not negotiated. Mutually agreed capabilities: ['tools']
[*] Invoking 'tools': DISPATCHED
    Adapter Output: Deterministic local mock output for 'tools'

[*] Total Calls Reached Adapter: 1 (Only 'tools', never 'resources')

--- Identified Real-Service Behaviors NOT Established by Mock ---
 1. Network transport dynamics (zero latency, no socket timeouts or dropped packets)
 2. Authentication & authorization (no token validation, RBAC, or expired credential checks)
 3. Dynamic capability mutation (server capabilities are static fixtures)
 4. Actual LLM generation (no GPU compute, KV-cache allocation, or token streaming)
```

### Running Automated Checks
```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t025 -p "test_*.py" -v
```
All 6 test cases verify canonical negotiation, pre-dispatch rejection, interface conformance, boundary sets, documented mock limitations, and fault detection.
