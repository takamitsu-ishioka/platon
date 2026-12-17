#!/usr/bin/env bash
# Fetch one public note.com article and write note's own JSON to stdout.
# Uses the undocumented API behind the article page; it may change without notice.
#   http_command: curl or curl.exe
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <note_url> <http_command>"
    echo "example: $NAME https://note.com/kisaburo_y/n/n6ea2e9b7101c curl > _article.json"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 2 )) && usage "Too few arguments"
(( $# > 2 )) && usage "Too many arguments"
[[ "$1" =~ ^https://note\.com/[A-Za-z0-9_]+/n/(n[a-z0-9]+)/?$ ]] || usage "Not a note article URL: $1"
key="${BASH_REMATCH[1]}"
if ! "$2" -sS --fail --max-time 60 "https://note.com/api/v3/notes/$key"; then
  echo "$NAME: could not fetch $1" >&2
  echo "Next: open the article in a browser to check that it is public, then run again." >&2
  exit 1
fi
echo "Next: save this as article.json and pass it to note_article_to_replay.sh or platon_replay_compare.sh" >&2
