#!/usr/bin/env bash
# Open the pull request for a month the monthly job proposes.
#
#   scripts/open_proposal.sh <notes>
#
# <notes> is the folder `python -m sazips.monthly` wrote: proposal.json, body.md and commit.txt. That command
# has already changed the three files a proposal changes, under published/, in this working tree. This script
# commits them on the proposal's own branch, pushes it, and opens the pull request, or brings the open one's
# words up to date when the job is run again for the same pull.
#
# It changes nothing on main and publishes nothing. Merging is the owner's.
#
# It needs git, the GitHub CLI with GH_TOKEN set, and python3. ADDRESSES names a file of preview addresses,
# one a line, to put in the pull request, and SPANISH_ADDRESSES the same for the Spanish site's preview;
# OWNER is who to assign it to.

set -euo pipefail

notes="${1:?the folder of notes the monthly job wrote}"
read_note() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$notes/proposal.json" "$1"; }

if [ "$(read_note propose)" != "True" ]; then
  echo "Nothing is proposed, so there is no pull request to open."
  exit 0
fi
branch="$(read_note branch)"
title="$(read_note title)"

# Put the preview's address where the body leaves room for it.
python3 - "$notes/body.md" "${ADDRESSES:-}" "${SPANISH_ADDRESSES:-}" <<'PY'
import sys
from pathlib import Path
body = Path(sys.argv[1])
mark = "<!-- the preview's address goes here -->"
read = lambda name: [line.strip() for line in Path(name).read_text().splitlines() if line.strip()] if name and Path(name).exists() else []
found, spanish = read(sys.argv[2]), read(sys.argv[3])
listed = lambda addresses: "\n".join(f"- {address}" for address in addresses)
if found:
    said = "The preview of the whole site as it would be rebuilt. Anyone with the address can open it:\n\n" + listed(found)
    if spanish:
        said += "\n\nThe same in Spanish:\n\n" + listed(spanish)
else:
    said = "No preview address was recorded for this run."
text = body.read_text(encoding="utf-8")
if mark in text:
    body.write_text(text.replace(mark, said), encoding="utf-8")
PY

git switch --quiet --create "$branch"
git add published
if git diff --cached --quiet; then
  echo "refused: the proposal changes nothing under published/." >&2
  exit 1
fi
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit --quiet -F "$notes/commit.txt"

if git ls-remote --exit-code --heads origin "$branch" > /dev/null; then
  # The job ran before for this pull. A pull is never changed, so the branch should already say the same.
  git fetch --quiet origin "$branch"
  if ! git diff --quiet FETCH_HEAD HEAD -- published; then
    echo "refused: the branch $branch is already on GitHub and proposes something else. Look at it before running this again." >&2
    exit 1
  fi
  echo "The branch $branch is already on GitHub with this proposal."
else
  git push --quiet origin "HEAD:refs/heads/$branch"
  echo "Pushed the branch $branch."
fi

number="$(gh pr list --repo "$GITHUB_REPOSITORY" --head "$branch" --state open --json number --jq '.[0].number // empty')"
if [ -n "$number" ]; then
  gh pr edit "$number" --repo "$GITHUB_REPOSITORY" --title "$title" --body-file "$notes/body.md" > /dev/null
  address="$(gh pr view "$number" --repo "$GITHUB_REPOSITORY" --json url --jq .url)"
  echo "Brought pull request #$number up to date: $address"
else
  # Assigned to the owner, so it reaches them even if they stop watching the repository.
  address="$(gh pr create --repo "$GITHUB_REPOSITORY" --base main --head "$branch" --title "$title" --body-file "$notes/body.md" --assignee "${OWNER:-}" \
    || gh pr create --repo "$GITHUB_REPOSITORY" --base main --head "$branch" --title "$title" --body-file "$notes/body.md")"
  echo "Opened the pull request: $address"
fi

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "**$title**"
    echo
    echo "The pull request: $address"
    echo
  } >> "$GITHUB_STEP_SUMMARY"
fi
