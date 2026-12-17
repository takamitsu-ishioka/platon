#!/usr/bin/env bash
# Attach the WAV files of platon_voice_synthesize.sh to a PLATON replay.json.
# Converts each WAV to MP3 as <media_dir>/voice_NNN_body.mp3 / voice_NNN_note.mp3
# and writes a new replay JSON with "audio" and "audio_credit" to stdout.
# The input JSON (stdin) is not modified. Needs ffmpeg.
# Put the output JSON next to <media_dir>, because build.py resolves media/ there.
#   bitrate_kbps: MP3 bitrate, e.g. 64
#   credit_file:  text file with the voice credit (joined into one line)
#   --dry-run: write nothing
#   --confirm: ask before writing
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME [--dry-run] [--confirm] <voice_dir> <media_dir> <bitrate_kbps> <credit_file> < replay.json > new.json"
    echo "example: $NAME _voice media 64 credit.txt < replay.json > _replay_voice.json"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

flags=()
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --dry-run|--confirm) flags+=("$1"); shift ;;
    *) usage "Unknown option: $1" ;;
  esac
done
(( $# < 4 )) && usage "Too few arguments"
(( $# > 4 )) && usage "Too many arguments"
[[ -t 0 ]] && usage "replay.json is expected on stdin"
[[ -r "$1/manifest.json" ]] || usage "Cannot read: $1/manifest.json"
[[ "$(basename "$2")" == media ]] || usage "media_dir must be named media: $2"
[[ "$3" =~ ^[1-9][0-9]*$ ]] || usage "Invalid bitrate: $3"
[[ -r "$4" ]] || usage "Cannot read: $4"
# A missing program is not a usage error: say only how to fix it.
command -v ffmpeg >/dev/null || {
  echo "$NAME: Command not found: ffmpeg" >&2
  echo "Next: sudo apt install ffmpeg, then run again" >&2
  exit 1
}

exec python3 -B "$SCRIPT_DIR/platon_voice_attach.py" "$@" ${flags[@]+"${flags[@]}"}
