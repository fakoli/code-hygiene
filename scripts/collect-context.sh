#!/usr/bin/env bash
set -euo pipefail

git_root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

if [ "$#" -eq 0 ]; then
  echo "usage: collect-context.sh <file>..." >&2
  exit 64
fi

print_existing() {
  awk 'NF && !seen[$0]++' | while IFS= read -r path; do
    if [ -e "$path" ]; then
      printf '%s\n' "$path"
    fi
  done
  return 0
}

echo "## repo"
printf '%s\n' "$git_root"

echo
echo "## scoped files"
for file in "$@"; do
  printf '%s\n' "$file"
done

echo
echo "## guidance files"
{
  printf '%s\n' \
    "$git_root/AGENTS.md" \
    "$git_root/CLAUDE.md" \
    "$git_root/CONTRIBUTING.md" \
    "$git_root/README.md"

  for file in "$@"; do
    dir="$(cd "$git_root" && dirname "$file")"
    while [ "$dir" != "." ] && [ "$dir" != "/" ]; do
      printf '%s\n' "$git_root/$dir/AGENTS.md"
      printf '%s\n' "$git_root/$dir/CLAUDE.md"
      dir="$(dirname "$dir")"
    done
  done
} | print_existing

echo
echo "## config files"
{
  printf '%s\n' \
    "$git_root/package.json" \
    "$git_root/pnpm-workspace.yaml" \
    "$git_root/yarn.lock" \
    "$git_root/package-lock.json" \
    "$git_root/pyproject.toml" \
    "$git_root/pytest.ini" \
    "$git_root/tox.ini" \
    "$git_root/Cargo.toml" \
    "$git_root/go.mod" \
    "$git_root/Package.swift" \
    "$git_root/.eslintrc" \
    "$git_root/.eslintrc.json" \
    "$git_root/eslint.config.js" \
    "$git_root/prettier.config.js" \
    "$git_root/ruff.toml"
} | print_existing

echo
echo "## nearby tests"
for file in "$@"; do
  base="${file%.*}"
  dir="$(dirname "$file")"
  name="$(basename "$base")"
  {
    printf '%s\n' \
      "$git_root/${base}.test.ts" \
      "$git_root/${base}.spec.ts" \
      "$git_root/${base}.test.tsx" \
      "$git_root/${base}.spec.tsx" \
      "$git_root/${base}_test.go" \
      "$git_root/${base}_test.py" \
      "$git_root/tests/${file}" \
      "$git_root/test/${file}" \
      "$git_root/$dir/${name}.test.ts" \
      "$git_root/$dir/${name}.spec.ts" \
      "$git_root/$dir/test_${name}.py"
  } | print_existing
done
