#!/usr/bin/env bash
# Synthesize a PLATON replay.json (stdin) into WAV files with a local
# VOICEVOX-compatible engine (AivisSpeech, VOICEVOX).
# Writes <out_dir>/NNN_body.wav, NNN_note.wav, all.wav and manifest.json.
# Unchanged events are skipped on the next run. replay.json is never modified.
# The list of written files goes to stdout as TSV.
#   http_command: curl (engine reachable from here) or
#                 curl.exe (WSL -> engine on the Windows side)
#   voices.tsv:   speaker <TAB> style_id <TAB> speed  (style_id "-" = silent)
#   readings.tsv: written form <TAB> reading
#   --dry-run: write nothing, do not call synthesis
#   --confirm: ask before writing
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME [--dry-run] [--confirm] <engine_url> <http_command> <voices.tsv> <readings.tsv> <out_dir> < replay.json"
    echo "example: $NAME http://127.0.0.1:10101 curl.exe voices.tsv readings.tsv _voice < replay.json"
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
(( $# < 5 )) && usage "Too few arguments"
(( $# > 5 )) && usage "Too many arguments"
[[ -t 0 ]] && usage "replay.json is expected on stdin"
[[ -r "$3" ]] || usage "Cannot read: $3"
[[ -r "$4" ]] || usage "Cannot read: $4"
# A missing program is not a usage error: say only how to fix it.
command -v "$2" >/dev/null || {
  echo "$NAME: Command not found: $2" >&2
  echo "Next: for curl.exe, check WSL interop by running: cmd.exe /c ver" >&2
  exit 1
}

exec python3 -B "$SCRIPT_DIR/platon_voice_synthesize.py" "$@" ${flags[@]+"${flags[@]}"}
