#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: candidate-smells.sh <file>..." >&2
  exit 64
fi

if ! command -v rg >/dev/null 2>&1; then
  echo "candidate-smells.sh: rg is required for smell scanning" >&2
  exit 69
fi

scan() {
  label="$1"
  pattern="$2"
  shift 2

  echo
  echo "## $label"
  rg --line-number --no-heading --color never --pcre2 "$pattern" "$@" || true
}

scan "nested or dense ternary candidates" '\?.*:' "$@"
scan "deeply indented branching candidates" '^\s{16,}(if|for|while|switch|case|catch|try|else\b)' "$@"
scan "type escape hatches" '(as any|: any|@ts-ignore|@ts-expect-error|eslint-disable)' "$@"
scan "broad python exceptions" '^\s*except(\s+Exception)?\s*:' "$@"
scan "empty catch blocks" 'catch\s*\([^)]*\)\s*\{\s*\}' "$@"
scan "vague local names" '\b(const|let|var)\s+(data|result|temp|tmp|obj|val|item)\b' "$@"
scan "avoidable dependency candidates" "(from ['\"](lodash|moment|date-fns|uuid|query-string|qs)['\"]|require\\(['\"](lodash|moment|date-fns|uuid|query-string|qs)['\"]\\)|import .+ from ['\"](lodash|moment|date-fns|uuid|query-string|qs)['\"])" "$@"
scan "one-implementation abstraction names" '\b(Abstract|Base|Factory|Provider|Strategy|Adapter|Manager)\b' "$@"
