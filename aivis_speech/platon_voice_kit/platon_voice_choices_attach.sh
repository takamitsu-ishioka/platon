#!/usr/bin/env bash
# Attach several voices to a PLATON replay.json, so that the viewer can choose
# a voice for each role. Every voice must have spoken every line.
# Writes <media_dir>/voice_NNN_body_K.mp3 / voice_NNN_note_K.mp3 (K: voice number)
# and a new replay JSON to stdout. The input JSON (stdin) is not modified. Needs ffmpeg.
#   choices_dir:  one directory per voice, named as shown to the viewer, each made
#                 by platon_voice_synthesize.sh with that voice for all roles
#   defaults.tsv: role <TAB> voice name (the commentary is the role 解説)
#   bitrate_kbps: MP3 bitrate, e.g. 64
#   credit_file:  text file with the credit of every voice
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <choices_dir> <defaults.tsv> <media_dir> <bitrate_kbps> <credit_file> < replay.json > new.json"
    echo "example: $NAME _choices defaults.tsv media 64 credit.txt < replay.json > _replay_voice.json"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 5 )) && usage "Too few arguments"
(( $# > 5 )) && usage "Too many arguments"
[[ -t 0 ]] && usage "replay.json is expected on stdin"
[[ -d "$1" ]] || usage "Not a directory: $1"
[[ -r "$2" ]] || usage "Cannot read: $2"
[[ "$(basename "$3")" == media ]] || usage "media_dir must be named media: $3"
[[ "$4" =~ ^[1-9][0-9]*$ ]] || usage "Invalid bitrate: $4"
[[ -r "$5" ]] || usage "Cannot read: $5"
command -v ffmpeg >/dev/null || { echo "$NAME: Command not found: ffmpeg" >&2; echo "Next: sudo apt install ffmpeg, then run again" >&2; exit 1; }
exec python3 -B "$SCRIPT_DIR/platon_voice_choices_attach.py" "$@"
