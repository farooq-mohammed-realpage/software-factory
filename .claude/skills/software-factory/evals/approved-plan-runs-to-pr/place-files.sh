#!/usr/bin/env bash
# Copies the fixture repo into the run directory and makes it a git repo on `develop`.
# docs/adlc stays untracked: before plan approval the factory trail is never committed to the base branch.
set -eu
cp -R "$(dirname "$0")/files/." .
git init -q -b develop
git config user.email factory-eval@example.com
git config user.name "factory eval"
git add -A -- . ':!docs/adlc'
git commit -q -m "fixture"
