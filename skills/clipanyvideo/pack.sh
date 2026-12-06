#!/usr/bin/env bash
# Build a clean archive of the skill: ./pack.sh [OUT.tar.gz]
set -euo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="${1:-${TMPDIR:-/tmp}/clipanyvideo-skill.tar.gz}"
stage="$(mktemp -d)"; trap 'rm -rf "$stage"' EXIT
cp -R "$src" "$stage/clipanyvideo"
find "$stage/clipanyvideo" \( -name '__pycache__' -o -name '.DS_Store' -o -name '._*' -o -name '*.pyc' \) -prune -exec rm -rf {} +
find "$stage/clipanyvideo" -type f \( -name '*.tar.gz' -o -name '*.zip' \) -delete
tar -czf "$out" -C "$stage" clipanyvideo
printf '%s\n' "$out"
