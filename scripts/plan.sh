#!/usr/bin/env bash
# Decide what this run should do. Prints key=value lines:
#   tag, version, private (true/false), action (build, notify, refuse or nothing)
# The daily check acts only on a new Firefox release. While the repository is private nothing is
# built, because GitHub's machines for private repositories are too small and the build hangs.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source config.env

tag="$(./scripts/latest-tag.sh)"
[ -n "$tag" ]
version="$(sed -E 's/^FIREFOX(-ANDROID)?_(.*)_RELEASE$/\2/; s/_/./g' <<<"$tag")"
private="$(gh api "repos/$GITHUB_REPOSITORY" --jq .private)"

may_build=true
if [ "$private" = true ] && [ "$BUILD_WHEN_PRIVATE" != true ]; then may_build=false; fi

action=build
if [ "$GITHUB_EVENT_NAME" = schedule ]; then
  releases="$(gh api "repos/$GITHUB_REPOSITORY/releases?per_page=100" --jq '.[].tag_name')"
  issues="$(gh api "repos/$GITHUB_REPOSITORY/issues?state=open&per_page=100" --jq '.[].title')"
  if grep -qE "^v${version//./\\.}-" <<<"$releases"; then
    action=nothing # Already built.
  elif grep -qxF "Update to Firefox $version failed" <<<"$issues"; then
    action=nothing # Already failed. Don't spend build minutes on it every day.
  elif [ "$may_build" = false ]; then
    action=notify
  fi
elif [ "$may_build" = false ]; then
  if [ "$GITHUB_EVENT_NAME" = push ]; then action=nothing; else action=refuse; fi
fi
printf 'tag=%s\nversion=%s\nprivate=%s\naction=%s\n' "$tag" "$version" "$private" "$action"
