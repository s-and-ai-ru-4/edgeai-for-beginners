#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

echo "=== Running Task R04-T026 Automated Checks ==="
cd "${REPO_ROOT}"

python3 work/R04-T026/run_checks.py
