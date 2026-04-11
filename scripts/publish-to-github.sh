#!/usr/bin/env bash
# Create the middle-earth repo on GitHub (if missing) and push main + tags.
# Prerequisites: gh CLI, gh auth login, git commits present locally.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OWNER="${GITHUB_REPO_OWNER:-Shadow-Council-Software}"
REPO_NAME="${GITHUB_REPO_NAME:-middle-earth}"
FULL_NAME="${OWNER}/${REPO_NAME}"

if ! command -v gh >/dev/null 2>&1; then
  echo "Install GitHub CLI: https://cli.github.com/"
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "Run: gh auth login"
  exit 1
fi

if git remote get-url origin >/dev/null 2>&1; then
  echo "Remote origin exists; pushing..."
  git push -u origin main --tags
  exit 0
fi

if gh repo view "${FULL_NAME}" >/dev/null 2>&1; then
  echo "Repo ${FULL_NAME} exists on GitHub; adding origin and pushing..."
  git remote add origin "https://github.com/${FULL_NAME}.git"
  git push -u origin main --tags
  exit 0
fi

echo "Creating ${FULL_NAME} on GitHub and pushing..."
gh repo create "${FULL_NAME}" --public --source=. --remote=origin --push
