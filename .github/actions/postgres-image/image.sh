#!/usr/bin/env bash
# The Postgres image $IMAGE from postgres-image.tar, which action.yml restores from
# the Actions cache.
#
# $THIS_MONTHS is "true" when that file is this month's: load it, nothing to pull.
# Otherwise pull the image and write the file anew (pulled=true: action.yml caches
# it); if the registry refuses, an earlier month's file will do until the next run.
set -e
FILE=postgres-image.tar

if [ -f "$FILE" ]; then
  docker load -q -i "$FILE"
  [ "$THIS_MONTHS" != true ] || exit 0
fi

for i in 1 2 3; do
  if docker pull -q "$IMAGE"; then
    docker save -o "$FILE" "$IMAGE"
    echo "pulled=true" >> "$GITHUB_OUTPUT"
    exit 0
  fi
  [ "$i" = 3 ] || sleep 10
done

if [ -f "$FILE" ]; then
  echo "::warning::Could not pull $IMAGE: using the cached image of an earlier month"
else
  echo "::error::Could not pull $IMAGE, and there is no cached one"
  exit 1
fi
