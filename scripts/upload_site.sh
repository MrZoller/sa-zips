#!/usr/bin/env bash
# Upload a built site to the project's Cloudflare Pages, as a preview.
#
#   scripts/upload_site.sh <built site> <name>     upload it under <name>: its address is <name>.<project>.pages.dev
#   scripts/upload_site.sh --check                 only ask Cloudflare whether it accepts the upload token
#
# A Pages project serves one branch at the project's own address, which is where sazips.com will point, and
# gives an upload under any other name a preview address. This script refuses that one branch. Publishing is
# not built, and when it is it will be a step of its own that says so.
#
# The token comes from the environment and is never printed: CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID.
# Wrangler, Cloudflare's tool, is fetched at one exact version because it is handed that token.

set -euo pipefail

PROJECT="${PROJECT:-sazips}"
SERVED="main"                               # the branch the project's own address serves
WRANGLER="${WRANGLER:-wrangler@4.169.1}"
export WRANGLER_SEND_METRICS=false

if [ "${1:-}" = "--check" ]; then
  npx --yes "$WRANGLER" pages project list
  exit 0
fi

site="${1:?the built site folder}"
name="${2:?the name to upload it under}"
notes="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"

if [ "$name" = "$SERVED" ]; then
  echo "refused: \"$SERVED\" is the branch the site's own address serves. This script uploads previews only." >&2
  exit 2
fi
if ! [[ "$name" =~ ^[a-z0-9]([a-z0-9-]{0,26}[a-z0-9])?$ ]]; then
  echo "refused: \"$name\" cannot name a preview. Use lower-case letters, digits and hyphens, 28 characters at most." >&2
  exit 2
fi
if [ ! -f "$site/index.html" ]; then
  echo "refused: $site holds no index.html, so it is not a built site." >&2
  exit 2
fi
if [ ! -f "$site/404.html" ]; then
  echo "refused: $site holds no 404.html. Without one, Cloudflare answers every wrong address with the first page." >&2
  exit 2
fi

# The site is not launched: ask search engines to leave a preview alone.
printf '/*\n  X-Robots-Tag: noindex\n' > "$site/_headers"

projects="$(npx --yes "$WRANGLER" pages project list --json)"
if ! grep -q "\"$PROJECT\"" <<<"$projects"; then
  npx --yes "$WRANGLER" pages project create "$PROJECT" --production-branch "$SERVED"
fi

npx --yes "$WRANGLER" pages deploy "$site" --project-name "$PROJECT" --branch "$name" | tee "$notes/uploaded.txt"

# Where it went, for the step that follows and for the run's summary.
grep -oE 'https://[A-Za-z0-9.-]+\.pages\.dev' "$notes/uploaded.txt" | sort -u > "$notes/addresses.txt" || true
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "- $(find "$site" -type f | wc -l) files in the site. Cloudflare's free plan allows 20,000."
    echo
    echo "The preview, under the name \`$name\`. Anyone with the address can open it:"
    echo
    sed 's/^/- /' "$notes/addresses.txt"
    echo
  } >> "$GITHUB_STEP_SUMMARY"
fi
