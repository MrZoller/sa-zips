#!/usr/bin/env bash
# Decide whether the evening run of the month's edition goes on.
#
#   scripts/is_a_month_due.sh <the watch's checks.csv>
#
# It goes on only when all of these hold:
#   - the watch's record shows both of the city's files whole through a month the site does not have
#     (python -m sazips.published due, which asks the city nothing),
#   - no open issue says an earlier run failed,
#   - no open pull request already proposes that month.
# Each is asked again the next evening, so a day that is missed is made up, and a job that stays broken does
# not pull and store a snapshot every day. A run started by hand always goes on.
#
# It writes due=true or due=false to $GITHUB_OUTPUT and says why, on the screen and in the run's summary.
# It needs python3 and the GitHub CLI with GH_TOKEN set. FAILING is the title of the issue a failed run opens.

set -euo pipefail

checks="${1:-}"
output="${GITHUB_OUTPUT:-/dev/null}"
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"
say() { echo "$1" | tee -a "$summary"; }

printf "### The month's edition\n\n" >> "$summary"
if [ "${BY_HAND:-false}" = "true" ]; then
  say "Started by hand."
  echo "due=true" >> "$output"
  exit 0
fi

why="$(mktemp)"
if ! month="$(python3 -m sazips.published due "$checks" ${RECORD:+--record "$RECORD"} 2> "$why")"; then
  cat "$why" >&2
  exit 1
fi
say "$(cat "$why")"
if [ -z "$month" ]; then
  echo "due=false" >> "$output"
  exit 0
fi

failing="$(gh issue list --repo "$GITHUB_REPOSITORY" --state open --search "in:title \"$FAILING\"" --json number --jq '.[0].number // empty')"
if [ -n "$failing" ]; then
  say "Issue #$failing says an earlier run failed. Nothing is done until that issue is closed."
  echo "due=false" >> "$output"
  exit 0
fi

open="$(gh pr list --repo "$GITHUB_REPOSITORY" --state open --json number,headRefName \
  --jq "[.[] | select(.headRefName | startswith(\"edition/$month/\"))][0].number // empty")"
if [ -n "$open" ]; then
  say "Pull request #$open already proposes $month. Nothing more is done until it is merged or closed."
  echo "due=false" >> "$output"
  exit 0
fi

echo "due=true" >> "$output"
