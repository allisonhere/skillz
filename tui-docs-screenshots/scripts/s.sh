#!/usr/bin/env bash
# usage: s.sh SESSION OUT.png [--drop-banner]   render the session's screen to a 2x PNG.
# --drop-banner blanks the bottom row when it shows a sandbox-only "keychain unavailable" banner.
exec python3 "$(dirname "$0")/shot.py" "$@"
