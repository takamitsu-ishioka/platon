#!/usr/bin/env bash
# Build a PLATON page with recorded voices from one work directory:
# synthesize -> attach -> build -> unpack. Runs the single-purpose scripts in order.
# Unchanged voices are reused. The previous _site is replaced only after success.
# The work directory holds: replay.json, media/, voices.tsv, readings.tsv, credit.txt
# Written there: _voice/, media/voice_*.mp3, _replay_voice.json, _platon_voice.zip, _site/
#   platon_dir:   a checkout of PLATON that supports "audio"
#   http_command: curl, or curl.exe from WSL for an engine on the Windows side
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$0")"

usage() {
  {
    echo "$NAME: $1"
    echo "usage: $NAME <work_dir> <platon_dir> <engine_url> <http_command> <bitrate_kbps>"
    echo "example: $NAME works/mono_wa_jitsuzai_shinai ../.. http://127.0.0.1:10101 curl.exe 64"
    echo
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"
  } >&2
  exit 2
}

[[ "${1:-}" == --* ]] && usage "Unknown option: $1"
(( $# < 5 )) && usage "Too few arguments"
(( $# > 5 )) && usage "Too many arguments"
work="$1"; platon="$2"; url="$3"; http="$4"; bitrate="$5"
for file in replay.json voices.tsv readings.tsv credit.txt; do
  [[ -r "$work/$file" ]] || usage "Cannot read: $work/$file"
done
[[ -r "$platon/scripts/build.py" ]] || usage "Not a PLATON checkout: $platon"
grep -q 'audio_credit' "$platon/scripts/build.py" || {
  echo "$NAME: this PLATON checkout does not support recorded audio: $platon" >&2
  echo "Next: update the PLATON checkout." >&2
  exit 1
}

echo "[1/4] synthesize" >&2
"$SCRIPT_DIR/platon_voice_synthesize.sh" "$url" "$http" "$work/voices.tsv" "$work/readings.tsv" "$work/_voice" < "$work/replay.json" > "$work/_voice_list.tsv"
echo "[2/4] attach" >&2
"$SCRIPT_DIR/platon_voice_attach.sh" "$work/_voice" "$work/media" "$bitrate" "$work/credit.txt" < "$work/replay.json" > "$work/_replay_voice.json"
echo "[3/4] build" >&2
rm -rf "$work/_platon_voice.zip.new" "$work/_site.new"
python3 -B "$platon/scripts/build.py" "$work/_replay_voice.json" "$work/_platon_voice.zip.new"
echo "[4/4] unpack" >&2
python3 -m zipfile -e "$work/_platon_voice.zip.new" "$work/_site.new"
mv -f "$work/_platon_voice.zip.new" "$work/_platon_voice.zip"
rm -rf "$work/_site"
mv "$work/_site.new" "$work/_site"
echo "$work/_site/index.html"
echo "Done. Next: open the page, turn on 対話 and 解説 in 読み上げ, and listen before publishing." >&2
