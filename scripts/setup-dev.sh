#!/usr/bin/env bash
set -euo pipefail

# setup-dev.sh - bootstrap developer environment for this repo
# - configures local git hooks to .githooks
# - ensures prepare-commit-msg hook is executable
# Usage: ./scripts/setup-dev.sh

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

echo "Setting git hooks path to .githooks"
git config core.hooksPath .githooks

HOOK_FILE=.githooks/prepare-commit-msg
if [ -f "$HOOK_FILE" ]; then
  echo "Making sure $HOOK_FILE is executable"
  chmod +x "$HOOK_FILE"
else
  echo "Warning: $HOOK_FILE not found"
fi

echo "Setup complete. To bypass the Co-authored-by filter for a commit, run:\n  export KEEP_COPILOT_COAUTHOR=1"

echo "Run 'git config --local --get core.hooksPath' to verify."
