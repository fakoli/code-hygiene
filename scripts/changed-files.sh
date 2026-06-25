#!/usr/bin/env bash
set -euo pipefail

mode="${1:-all}"
diff_filter="${CODE_SIMPLIFIER_DIFF_FILTER:-ACMRTUXB}"

ensure_git_repo() {
  git rev-parse --show-toplevel >/dev/null 2>&1 || {
    echo "changed-files.sh: not inside a git repository" >&2
    exit 2
  }
}

dedupe() {
  awk 'NF && !seen[$0]++'
}

ensure_git_repo

case "$mode" in
  all|auto)
    {
      git diff --name-only --diff-filter="$diff_filter"
      git diff --cached --name-only --diff-filter="$diff_filter"
    } | dedupe
    ;;
  unstaged)
    git diff --name-only --diff-filter="$diff_filter" | dedupe
    ;;
  staged)
    git diff --cached --name-only --diff-filter="$diff_filter" | dedupe
    ;;
  base)
    base_ref="${2:-origin/main}"
    git diff --name-only --diff-filter="$diff_filter" "$base_ref"...HEAD | dedupe
    ;;
  *)
    echo "usage: changed-files.sh [all|unstaged|staged|base [base-ref]]" >&2
    exit 64
    ;;
esac
