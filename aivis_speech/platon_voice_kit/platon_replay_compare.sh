#!/usr/bin/env bash
# Compare the wording of a replay JSON (stdin) with the note article it came from.
# Whitespace, line breaks, bullet marks and trailing hashtags are ignored.
# Commentary is not compared. Also lists the parts still marked 要記入.
# Differences go to stdout as TSV. Exit code: 0 same, 1 different or unfinished.
#   article.json: output of note_article_fetch.sh
#   speakers.tsv: heading in the article (without colon) <TAB> speaker label
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <article.json> <speakers.tsv>"
    echo "example: $NAME _article.json speakers.tsv < replay.json"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 2 )) && usage "Too few arguments"
(( $# > 2 )) && usage "Too many arguments"
[[ -t 0 ]] && usage "input is expected on stdin"
[[ -r "$1" ]] || usage "Cannot read: $1"
[[ -r "$2" ]] || usage "Cannot read: $2"
exec python3 -B "$SCRIPT_DIR/platon_replay_compare.py" "$@"
