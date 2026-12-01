# R04-T040: Token-budget preflight

Local, deterministic example for *Module01/02.RealWorldCaseStudies.md*, Section 2.

## Run
Prerequisites: Python 3 standard library only. No model download, paid provider, GPU or device.

## Contract
| Input | Budget | Retained | Removed | Truncated |
|---|---|---|---|---|
| `"one two three four"` | 3 | `[one, two, three]` | 1 | yes |
| `""` | 3 | `[]` | 0 | no |
| any | -1 | `ValueError` | - | - |

## Two approaches compared (identical inputs)
1. **Direct**: `preflight()` scans characters, builds tokens, slices to the budget.
2. **Independent**: `str.split()` plus `max(0, n - budget)`, plus an explicit expected-result table.

## Limitations
- SIMULATION: the tokenizer is whitespace splitting, a teaching approximation, not the model's real tokenizer.
- Makes no claim about real hardware, cloud service behaviour or trained-model performance.
