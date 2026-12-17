#!/usr/bin/env bash
# Turn the JSON of note_article_fetch.sh (stdin) into a draft PLATON replay JSON (stdout).
# The wording is copied by program, so no AI retyping is involved.
# Splits at headings and at lines that are entirely bold. Downloads the pictures.
# Parts that need judgment are left as "要記入": summary, decisions, picture
# descriptions. Commentary is not generated. Trailing hashtags are dropped.
#   speakers.tsv: heading in the article (without colon) <TAB> speaker label
#   http_command: curl or curl.exe, used for the pictures
#   media_dir:    must be named media; existing pictures are never overwritten
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <speakers.tsv> <http_command> <media_dir>"
    echo "example: $NAME speakers.tsv curl media < _article.json > _draft.json"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 3 )) && usage "Too few arguments"
(( $# > 3 )) && usage "Too many arguments"
[[ -t 0 ]] && usage "input is expected on stdin"
[[ -r "$1" ]] || usage "Cannot read: $1"
[[ "$(basename "$3")" == media ]] || usage "media_dir must be named media: $3"
exec python3 -B "$SCRIPT_DIR/note_article_to_replay.py" "$@"
