# R04-T030 validation evidence

All commands were run from the repository root. The example uses only Python
3's standard library; each CLI invocation starts a fresh Python process.

## Tool versions

- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: macOS `27.2.1` (`26B131`)

## Scenario checks

| Input | Expected | Actual |
| --- | --- | --- |
| `--prompt "one two three four" --budget 3` | Budget 3; 4 input tokens; retained `["one", "two", "three"]`; retained count 3; `truncated: true`; removed count 1; exit 0. | Matched: JSON reported those counts and tokens, with exit 0. |
| `--prompt "" --budget 3` | 0 input tokens; retained `[]`; retained count 0; `truncated: false`; removed count 0; exit 0. | Matched: JSON reported those counts and values, with exit 0. |
| `--prompt "one" --budget -1` | Reject the negative budget, report `budget must be non-negative`, and exit non-zero. | Matched: argparse reported that error and exited 2. |

Commands used:

```bash
python3 Module03/applied-labs/r04-t030/example.py --prompt "one two three four" --budget 3
python3 Module03/applied-labs/r04-t030/example.py --prompt "" --budget 3
python3 Module03/applied-labs/r04-t030/example.py --prompt "one" --budget -1
```

## Automated and mutation checks

Command:

```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t030 -p "test_*.py"
```

Expected and actual: **5 tests run, all passed**, exit 0.

A temporary copy of the test module was also run with its expected retained
tokens deliberately changed to `["wrong"]`. Expected: the test suite fails
non-zero. Actual: 5 tests ran, 1 failed with an assertion showing the actual
`["one", "two", "three"]` differs from `["wrong"]`. The temporary files were
removed after the check.
