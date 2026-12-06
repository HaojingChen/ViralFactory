#!/usr/bin/env bash
# Install the ClipAnyVideo skill for Claude Code, Codex, or any agent that reads
# Agent Skills folders.
#
#   ./install.sh                     # every agent found in $HOME (symlink)
#   ./install.sh claude codex        # only these
#   ./install.sh --project /path/to/repo   # into the repo's .claude/skills and .agents/skills
#   ./install.sh --copy ...          # copy instead of symlink
#
# Targets:
#   claude  -> ~/.claude/skills/clipanyvideo
#   codex   -> ~/.codex/skills/clipanyvideo
#   agents  -> ~/.agents/skills/clipanyvideo   (shared location read by Codex and other agents)
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME=clipanyvideo
MODE=link
PROJECT=""
TARGETS=()

while [ $# -gt 0 ]; do
  case "$1" in
    --copy) MODE=copy ;;
    --project) PROJECT="$2"; shift ;;
    claude|codex|agents) TARGETS+=("$1") ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

dest_for() {
  local root="${PROJECT:-$HOME}"
  case "$1" in
    claude) echo "$root/.claude/skills/$NAME" ;;
    codex)  echo "${CODEX_HOME:-$HOME/.codex}/skills/$NAME" ;;
    agents) echo "$root/.agents/skills/$NAME" ;;
  esac
}

if [ ${#TARGETS[@]} -eq 0 ]; then
  if [ -n "$PROJECT" ]; then
    TARGETS=(claude agents)
  else
    [ -d "$HOME/.claude" ] && TARGETS+=(claude)
    [ -d "${CODEX_HOME:-$HOME/.codex}" ] && TARGETS+=(codex)
    [ ${#TARGETS[@]} -eq 0 ] && TARGETS=(agents)
  fi
fi

for t in "${TARGETS[@]}"; do
  if [ -n "$PROJECT" ] && [ "$t" = codex ]; then t=agents; fi
  d="$(dest_for "$t")"
  mkdir -p "$(dirname "$d")"
  if [ -e "$d" ] || [ -L "$d" ]; then
    if [ -L "$d" ] && [ "$(readlink -f "$d")" = "$SRC" ]; then
      echo "already installed: $d"; continue
    fi
    echo "exists, not touching: $d (remove it first to reinstall)" >&2; continue
  fi
  if [ "$MODE" = copy ]; then cp -R "$SRC" "$d"; else ln -s "$SRC" "$d"; fi
  echo "installed ($MODE): $d"
done

command -v ffmpeg >/dev/null || echo "note: ffmpeg not found on PATH; the scripts need ffmpeg/ffprobe >= 6" >&2
python3 -c 'import PIL' 2>/dev/null || echo "note: Pillow not installed; run: python3 -m pip install pillow" >&2
