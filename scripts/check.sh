#!/bin/sh
# The repository's check: run it before pushing. The deploy workflow runs it too.
set -eu
exec python3 -I "$(dirname "$0")/check.py"
