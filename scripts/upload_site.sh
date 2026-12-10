#!/usr/bin/env bash
# Upload a built site to one of the project's Cloudflare Pages projects: as a preview, or to publish it.
#
#   scripts/upload_site.sh <built site> <name>     upload it under <name>: its address is <name>.<the project's own address>
#   scripts/upload_site.sh --publish <built site>  publish it: upload it to the branch the project's own address serves,
#                                                  which is what the site's domain shows. Only GitHub's run on that
#                                                  branch may, so only what is merged is published
#   scripts/upload_site.sh --host                  say where the project's previews are served, as in sazips.pages.dev,
#                                                  and nothing else. It makes the project first if the account has none
#   scripts/upload_site.sh --check                 only ask Cloudflare whether it accepts the upload token, and say
#                                                  whether the project is there. It changes nothing
#
# Each language is a site of its own, in a Pages project of its own. PROJECT names the project: sazips, the English
# site's, unless it is set. The Spanish site's is sazips-es.
#
# A Pages project serves one branch at the project's own address, which is where the site's domain points, and
# gives an upload under any other name a preview address. A preview may not take that branch's name. Publishing is
# a step of its own that says so, --publish, and since launch the rebuild that follows a merge is the one job that
# takes it (.github/workflows/publish.yml): a test holds every other job to previews.
#
# A preview carries a header that asks search engines not to list it. A published site does not, at its own domain:
# only the project's own address at the host, which serves the same pages, is kept out of their lists.
#
# A preview's address is its name and the project's own address, so it is known before anything is uploaded: a job
# asks for it with --host and tells each site's build where the other will be. After an upload this script reads
# where Cloudflare's tool says the preview is, and fails if that is anywhere else: the other site's pages link it.
# When the tool does not say, which it does not when Cloudflare is slow to confirm an upload, the run is given a
# warning with the address to open.
#
# The token comes from the environment and is never printed: CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID.
# Wrangler, Cloudflare's tool, is fetched at one exact version because it is handed that token.

set -euo pipefail
shopt -s inherit_errexit      # a command whose answer is read into a name stops at its first failure too

PROJECT="${PROJECT:-sazips}"
SERVED="main"                               # the branch the project's own address serves
WRANGLER="${WRANGLER:-wrangler@4.169.1}"
export WRANGLER_SEND_METRICS=false

# What a run should say where its owner will see it: in the log, and as a note on the run when GitHub runs it.
# The line for the log goes to the error stream, and so does the note when this script was asked for an answer
# that another step reads (--host): that answer is then the only thing printed.
NOTES=1
if [ "${1:-}" = "--host" ]; then NOTES=2; fi
say() {
  echo "$1" >&2
  if [ -n "${GITHUB_ACTIONS:-}" ]; then echo "::${2:-notice}::$1" >&"$NOTES"; fi
}

# The project's own address at the host, read from Cloudflare's list of the account's projects on the input:
# the one of its addresses that ends in .pages.dev. Nothing when the account has no project of that name, and
# "?" when it has one and Cloudflare lists no such address for it.
host_of() {
  python3 -c '
import json, sys
for project in json.load(sys.stdin):
    if project.get("Project Name") == sys.argv[1]:
        hosts = [host.strip() for host in project.get("Project Domains", "").split(",") if host.strip().endswith(".pages.dev")]
        print(hosts[0] if hosts else "?")
        break
' "$PROJECT"
}

# The same, making the project first when the account has none. `$1` is the list already asked for, if it was.
host_or_make() {
  local projects="${1:-}" host
  if [ -z "$projects" ]; then
    projects="$(npx --yes "$WRANGLER" pages project list --json)"
  fi
  host="$(host_of <<<"$projects")"
  if [ -z "$host" ]; then
    npx --yes "$WRANGLER" pages project create "$PROJECT" --production-branch "$SERVED" >&2
    host="$(npx --yes "$WRANGLER" pages project list --json | host_of)"
  fi
  if ! [[ "$host" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?\.pages\.dev$ ]]; then
    say "refused: Cloudflare lists no address ending in .pages.dev for the project \"$PROJECT\", so where its previews are served is not known." error
    exit 1
  fi
  echo "$host"
}

if [ "${1:-}" = "--check" ]; then
  host="$(npx --yes "$WRANGLER" pages project list --json | host_of)"
  if [ -n "$host" ]; then
    say "Cloudflare accepted the token. Previews of the project \"$PROJECT\" are served under $host."
  else
    say "Cloudflare accepted the token. The account has no project named \"$PROJECT\" yet: the first run that uploads makes it."
  fi
  exit 0
fi

if [ "${1:-}" = "--host" ]; then
  host="$(host_or_make)"
  say "Previews of the project \"$PROJECT\" are served under $host."
  echo "$host"
  exit 0
fi

publish=""
if [ "${1:-}" = "--publish" ]; then
  publish=1
  shift
fi
site="${1:?the built site folder}"
notes="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"

if [ -n "$publish" ]; then
  # Only what is merged is published: this is the rebuild's step, run by GitHub on the branch a merge changes.
  if [ $# -ne 1 ]; then
    echo "refused: --publish takes the built site and nothing else. A published site has no name of its own." >&2
    exit 2
  fi
  if [ -z "${GITHUB_ACTIONS:-}" ] || [ "${GITHUB_REF:-}" != "refs/heads/$SERVED" ]; then
    echo "refused: a site is published only by GitHub's run on \"$SERVED\", so that nothing is published that is not merged." >&2
    exit 2
  fi
  name="$SERVED"
else
  name="${2:?the name to upload it under}"
  if [ "$name" = "$SERVED" ]; then
    echo "refused: \"$SERVED\" is the branch the site's own address serves. A preview cannot take its name: publishing is --publish." >&2
    exit 2
  fi
  if ! [[ "$name" =~ ^[a-z0-9]([a-z0-9-]{0,26}[a-z0-9])?$ ]]; then
    echo "refused: \"$name\" cannot name a preview. Use lower-case letters, digits and hyphens, 28 characters at most." >&2
    exit 2
  fi
fi
if [ ! -f "$site/index.html" ]; then
  echo "refused: $site holds no index.html, so it is not a built site." >&2
  exit 2
fi
if [ ! -f "$site/404.html" ]; then
  echo "refused: $site holds no 404.html. Without one, Cloudflare answers every wrong address with the first page." >&2
  exit 2
fi

if [ -n "$publish" ]; then
  # The published site may be listed by search engines at its own domain. The project's own address at the host
  # serves the same pages, and so does each upload's own address: those two are kept out, so a page is listed once.
  printf 'https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n\nhttps://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n' > "$site/_headers"
else
  # A preview is not the site: ask search engines to leave it alone.
  printf '/*\n  X-Robots-Tag: noindex\n' > "$site/_headers"
fi

projects="$(npx --yes "$WRANGLER" pages project list --json)"
host="$(host_or_make "$projects")"
expected="https://$name.$host"
if [ -n "$publish" ]; then expected="https://$host"; fi

npx --yes "$WRANGLER" pages deploy "$site" --project-name "$PROJECT" --branch "$name" | tee "$notes/uploaded-$PROJECT.txt"

# Where it went, for the step that follows and for the run's summary.
grep -oE 'https://[A-Za-z0-9.-]+\.pages\.dev' "$notes/uploaded-$PROJECT.txt" | sort -u > "$notes/addresses-$PROJECT.txt" || true
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "- $(find "$site" -type f | wc -l) files in the site. Cloudflare's free plan allows 20,000."
    echo
    if [ -n "$publish" ]; then
      echo "Published to the project \`$PROJECT\`. It is served at $expected and at the domain that points to the project. This upload's own address:"
    else
      echo "The preview, under the name \`$name\` in the project \`$PROJECT\`. Anyone with the address can open it:"
    fi
    echo
    sed 's/^/- /' "$notes/addresses-$PROJECT.txt"
    echo
  } >> "$GITHUB_STEP_SUMMARY"
fi

# A published site is at the project's own address, which no upload moves: there is nothing to compare.
if [ -n "$publish" ]; then
  say "Published the project \"$PROJECT\": it is served at $expected and at the domain that points to the project."
  exit 0
fi

# The other site's pages were told this preview would be at its name and the project's own address. If Cloudflare's
# tool says it put the upload anywhere else, their link to it opens nothing: fail, so that the run is looked at.
aliased="$(grep -oE 'Deployment alias URL: https://[A-Za-z0-9.-]+\.pages\.dev' "$notes/uploaded-$PROJECT.txt" | head -n 1 | sed 's/^Deployment alias URL: //' || true)"
if [ "$aliased" = "$expected" ]; then
  say "Uploaded to the project \"$PROJECT\": $expected"
elif [ -n "$aliased" ]; then
  say "The upload to the project \"$PROJECT\" is at $aliased, not at $expected, where the other site's pages were told it would be." error
  exit 1
else
  say "Cloudflare's tool did not say where it put the upload named \"$name\" in the project \"$PROJECT\". It should be at $expected: open it to see." warning
fi
