#!/bin/sh
# Hourly job: redraw the embeddable plot and publish it on GitHub Pages.
#
# GitHub Pages serves this repository's gh-pages branch. Each run replaces that
# branch with a single commit holding main's files plus the new plot, so the
# hourly pictures never pile up in the history. main itself is never pushed to.
#
#   1. bring the checkout up to date with main (fast-forward only)
#   2. draw embed/klamath_recent.png, data.json and status.json (s06 --embed)
#   3. copy main's files and the plot to a temporary folder, commit, force-push to gh-pages
#
# If any step fails the script stops there, and the published plot stays as it was.
# The embed page marks the plot in red once it is more than 3 hours old.
#
# Settings (environment variables):
#   KLAMATH_PYTHON      python of the environment with the packages (required)
#   KLAMATH_PAGES_KEY   ssh deploy key with write access to the repository (required)
#   KLAMATH_PAGES_REPO  where to push (default git@github.com:CeNCOOS/KlamathBuoyComparison.git)
#
# Crontab on concave (see "Hourly update" in README.md):
#   25 * * * * KLAMATH_PYTHON=... KLAMATH_PAGES_KEY=... /path/to/deploy/publish_embed.sh > /path/to/embed.log 2>&1
set -eu

cd "$(dirname "$0")/.."
PYTHON="${KLAMATH_PYTHON:?set KLAMATH_PYTHON to the python of the environment}"
KEY="${KLAMATH_PAGES_KEY:?set KLAMATH_PAGES_KEY to the deploy key}"
REPO="${KLAMATH_PAGES_REPO:-git@github.com:CeNCOOS/KlamathBuoyComparison.git}"
BRANCH=gh-pages

# One run at a time: if the last run is still going, skip this one.
exec 9>.publish.lock
if ! flock -n 9; then
    echo "$(date -u '+%Y-%m-%d %H:%M UTC') previous run still going; skipped"
    exit 0
fi

[ -z "${KLAMATH_UPDATED:-}" ] && echo "== $(date -u '+%Y-%m-%d %H:%M:%S UTC') klamath embed"
# BatchMode: fail at once instead of waiting for a password that cron can never type.
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=20 -i $KEY -o IdentitiesOnly=yes"

if [ -z "${KLAMATH_UPDATED:-}" ]; then
    git fetch -q "$REPO" main
    git merge -q --ff-only FETCH_HEAD
    # The merge may have changed this script while it runs; start again with the new copy.
    KLAMATH_UPDATED=1 exec "$0" "$@"
fi
echo "main at $(git log -1 --format='%h %s')"

# -s: ignore packages in ~/.local, which would otherwise come before the environment's
"$PYTHON" -s s06_recent_conditions.py --embed embed

sha=$(git rev-parse --short HEAD)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive HEAD | tar -x -C "$work"
cp embed/klamath_recent.png embed/data.json embed/status.json "$work/embed/"
(
    cd "$work"
    git init -q
    git checkout -q -b "$BRANCH"
    git add -A
    # main's .gitignore keeps the plot out of main; here it is the point, so add it anyway
    git add -f embed/klamath_recent.png embed/data.json embed/status.json
    git -c user.name="Klamath embed hourly job" -c user.email="klamath-embed@noreply.invalid" \
        commit -q -m "Site from main $sha with the plot of $(date -u '+%Y-%m-%d %H:%M UTC')"
    git push -q --force "$REPO" "$BRANCH"
)
echo "published to $REPO $BRANCH"
