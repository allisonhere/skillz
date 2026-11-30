#!/usr/bin/env bash
# Start a terminal app in a detached tmux session with a CLEAN environment.
#
# usage: run.sh SESSION COLSxROWS [KEY=VAL ...] -- COMMAND [ARGS...]
#   e.g. run.sh shot 150x48 HOME=/tmp/sb XDG_CONFIG_HOME=/tmp/sb/config -- /tmp/myapp-dev
#
# `env -i` is deliberate: agent shells often export NO_COLOR=1 or TERM=dumb, and
# lipgloss/termenv then draw with no colors at all (the screenshot looks grey).
# Pass only what the app needs: its sandbox HOME/XDG dirs and any "disable the
# real keychain" switch.
set -euo pipefail
S=${1:?session}; SZ=${2:?COLSxROWS}; shift 2
ENVS=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do ENVS+=("$1"); shift; done
[ "${1:-}" = "--" ] || { echo "missing -- before the command" >&2; exit 2; }
shift
tmux kill-session -t "$S" 2>/dev/null || true
tmux -f /dev/null new-session -d -s "$S" -x "${SZ%x*}" -y "${SZ#*x}" \
  "$(printf '%q ' env -i PATH=/usr/bin:/bin TERM=xterm-256color COLORTERM=truecolor "${ENVS[@]}" "$@")"
tmux set -g escape-time 0
