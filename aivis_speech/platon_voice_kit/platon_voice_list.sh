#!/usr/bin/env bash
# Write the voices installed in a VOICEVOX-compatible engine to stdout as TSV:
# style_id <TAB> speaker <TAB> style. Use the ids in voices.tsv.
#   http_command: curl, or curl.exe from WSL for an engine on the Windows side
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <engine_url> <http_command>"
    echo "example: $NAME http://127.0.0.1:10101 curl.exe"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 2 )) && usage "Too few arguments"
(( $# > 2 )) && usage "Too many arguments"
exec python3 -B "$SCRIPT_DIR/platon_voice_list.py" "$@"
