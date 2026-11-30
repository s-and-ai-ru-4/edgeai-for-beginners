# R04-T054: Model-Manifest Selection — Offline Service Adapter

**Task:** R04-T054 (3 of 5) — offline-adapter lesson extension
**Lesson extended:** [Module02/05.mumodel.md](../../05.mumodel.md), Section 5 - Microsoft Mu Model Fundamentals
**Student:** Rehan Hussain (2601010282)

## Why this is here

Section 5 describes the Mu model as a system component built into
Windows 11, selected and run by the OS rather than reached through a
developer-facing API. A realistic piece of the logic *around* such a
system is model selection: given a device's RAM budget and the context
length an application needs, which candidate models (from some
manifest) actually fit, and why were the others excluded?

This lab does not call any real model manifest service, and the two
fixture entries (`Fixture A`, `Fixture B`) are invented teaching values,
not a claim about Mu's or any other shipped model's actual RAM or
context requirements.

### Status: TESTED, REAL EXECUTION

Everything in this lab runs today, offline, with the Python standard
library only — no network access, no real manifest service, no
hardware dependency.

## Design: the external dependency behind a callable interface

A real manifest would, in practice, be fetched over a network from a
model catalog service. This lab puts that external dependency behind
one interface, `ModelManifestProvider`, with a single method,
`get_manifest()`. Selection logic (`select_eligible_models`) depends
only on that interface — never on how a manifest was obtained.

`example.py` supplies one deterministic, offline adapter:

```python
class LocalSyntheticManifestAdapter(ModelManifestProvider):
    def get_manifest(self) -> list[ModelManifestEntry]:
        return [
            ModelManifestEntry(name="Fixture A", required_ram_gb=4.0, max_context=2048),
            ModelManifestEntry(name="Fixture B", required_ram_gb=8.0, max_context=4096),
        ]
```

### What the mock does not establish

`LocalSyntheticManifestAdapter` is deterministic and always returns the
same two entries. It does **not** establish, and should not be read as
a stand-in for:

- Network latency, timeouts, or partial/slow responses.
- Service availability, outages, or retry behavior.
- Authentication, authorization, or rate limiting.
- Manifest freshness, caching, or version negotiation.
- Concurrent-request or multi-client behavior.
- Any real model's actual RAM or context requirements.

`test_example.py` includes a second, independent adapter,
`_FailingManifestAdapter`, specifically to show that a provider *behind
the same interface* can fail (e.g. simulate a service outage with
`ConnectionError`), and that `select_eligible_models` does not swallow
that failure — the local adapter alone would never surface this case,
since it never raises.

## Fixture, invocation, and expected output

```python
from example import LocalSyntheticManifestAdapter, select_eligible_models

provider = LocalSyntheticManifestAdapter()
result = select_eligible_models(provider, ram_budget_gb=6.0, requested_context=1024)

# result.eligible -> [ModelManifestEntry(name='Fixture A', required_ram_gb=4.0, max_context=2048)]
# result.excluded -> [(ModelManifestEntry(name='Fixture B', ...), 'requires 8.0GB RAM, budget is 6.0GB')]
```

With a 6 GB RAM budget and a requested context of 1024:
- **Fixture A** (needs 4 GB RAM, supports up to 2048 context) — **admitted**.
- **Fixture B** (needs 8 GB RAM, supports up to 4096 context) — **excluded**: its 8 GB RAM requirement exceeds the 6 GB budget.

## Normal, boundary, and failure scenarios

| Scenario | Input | Expected result |
|---|---|---|
| Normal | 6 GB budget, context 1024 | Only Fixture A admitted; Fixture B excluded with a RAM reason |
| Boundary | RAM budget exactly 4 GB | Fixture A still admitted (`<=`, not `<`) |
| Boundary | Requested context exactly 2048 | Fixture A still admitted (`>=`, not `>`) |
| Boundary | Empty manifest | Nothing admitted, nothing excluded |
| Failure | RAM budget `0` or negative | `ValueError` raised |
| Failure | Requested context `0` | `ValueError` raised |
| Failure | Manifest provider raises (simulated outage) | The exception propagates; it is not swallowed |

## Files

- `example.py` — `ModelManifestEntry`, `ModelManifestProvider` (the
  callable interface), `LocalSyntheticManifestAdapter` (the
  deterministic local adapter), `select_eligible_models`, and a
  runnable demo (`python3 example.py`).
- `test_example.py` — 12 unit tests covering normal, boundary, failure,
  and interface-substitution scenarios.

## Running the checks

From the repository root:

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t054 -p "test_*.py"
```

All 12 tests pass and the command exits `0`. `test_a_wrong_eligible_list_would_fail`
documents, with an explicit `assertNotEqual`, the kind of wrong result
(ignoring the RAM budget entirely) that would make
`test_only_fixture_a_is_admitted` fail; a manual check confirms a
genuinely wrong expectation does make `python3 -m unittest` exit
non-zero.
