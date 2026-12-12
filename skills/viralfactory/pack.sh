#!/usr/bin/env bash
# Build a clean archive of the skill: ./pack.sh [OUT.tar.gz]
set -euo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="${1:-${TMPDIR:-/tmp}/viralfactory-skill.tar.gz}"
stage="$(mktemp -d)"; trap 'rm -rf "$stage"' EXIT
cp -R "$src" "$stage/viralfactory"
find "$stage/viralfactory" \( -name '__pycache__' -o -name 'node_modules' -o -name '.DS_Store' -o -name '._*' -o -name '*.pyc' \) -prune -exec rm -rf {} +
find "$stage/viralfactory" -type f \( -name '*.ttf' -o -name '*.otf' \) -delete   # fetched by `vf setup --install`
find "$stage/viralfactory" -type f \( -name '*.tar.gz' -o -name '*.zip' \) -delete
tar -czf "$out" -C "$stage" viralfactory
printf '%s\n' "$out"
