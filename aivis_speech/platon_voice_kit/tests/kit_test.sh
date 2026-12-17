#!/usr/bin/env bash
# Test the kit with a stand-in engine and a made-up article. No sound is checked.
# Port 10101 must be free: stop AivisSpeech first. Needs ffmpeg.
#   platon_dir: a checkout of PLATON that supports "audio"
set -euo pipefail
NAME="$(basename "$0")"
if (( $# != 1 )) || [[ ! -r "$1/scripts/build.py" ]]; then
  { echo "$NAME: expected one PLATON checkout"; echo "usage: $NAME <platon_dir>"; echo "example: $NAME ../.."
    awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "${BASH_SOURCE[0]}"; } >&2
  exit 2
fi
platon="$(cd "$1" && pwd)"; here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; kit="$here/.."
tmp="$(mktemp -d)"; engine=
trap '[[ -n "$engine" ]] && kill "$engine" 2>/dev/null; rm -rf "$tmp"' EXIT
ok() { echo "ok: $1" >&2; }
url=http://127.0.0.1:10101
if curl -s --noproxy '*' --max-time 2 "$url/version" >/dev/null; then echo "$NAME: port 10101 is in use. Next: stop AivisSpeech." >&2; exit 1; fi

# article -> draft -> comparison
python3 "$here/make_article.py" > "$tmp/article.json"
printf '私\tY\nChatGPT\tC\n' > "$tmp/sp.tsv"
"$kit/note_article_to_replay.sh" "$tmp/sp.tsv" "$here/fake_curl" "$tmp/media" < "$tmp/article.json" > "$tmp/draft.json" 2>/dev/null
python3 - "$tmp/draft.json" <<'P'
import json, sys
e = json.load(open(sys.argv[1]))["events"]
assert [x["speaker"] for x in e] == ["Y", "C", "C", "C", "C", "C"], e
assert e[0]["text"] == "問いの一行目？\n\n・誰から見て\n・誰が\n\n分からない。" and e[0]["images"][0]["src"] == "media/header.png"
assert e[1]["text"] == "これは、実は劣化の問題ですね。\n二行目 & 記号。"
assert e[2]["text"] == "見出し\n\nE(o,h,p,c,a)" and e[2]["images"][0]["src"] == "media/table1.png"
assert e[3]["text"] == "・項目一\n・項目二\nつまり、途中の太字。"
assert e[4] == {"speaker": "C", "text": "独立した太字。", "strong": True}
assert e[5]["text"] == "なお、続き。\n用語とは：\n説明です。\n結び。"
P
ok "article to draft"
status=0; "$kit/platon_replay_compare.sh" "$tmp/article.json" "$tmp/sp.tsv" < "$tmp/draft.json" >/dev/null 2>&1 || status=$?
[[ $status == 1 ]]; ok "unfinished draft is rejected"
sed 's/要記入/済/g' "$tmp/draft.json" > "$tmp/done.json"
"$kit/platon_replay_compare.sh" "$tmp/article.json" "$tmp/sp.tsv" < "$tmp/done.json" 2>/dev/null; ok "same wording is accepted"
for change in 's/分からない/分かる/' 's/独立した太字。/独立した。/' 's/"speaker": "Y"/"speaker": "C"/'; do
  status=0; sed "$change" "$tmp/done.json" | "$kit/platon_replay_compare.sh" "$tmp/article.json" "$tmp/sp.tsv" >/dev/null 2>&1 || status=$?
  [[ $status == 1 ]]
done; ok "changed words and a swapped speaker are found"

# voices -> page
python3 "$here/mock_engine.py" & engine=$!
for _ in $(seq 50); do curl -s --noproxy '*' "$url/version" >/dev/null && break; sleep 0.1; done
[[ "$("$kit/platon_voice_list.sh" "$url" curl 2>/dev/null | wc -l)" == 3 ]]; ok "voice list"
cp -r "$kit/works/mono_wa_jitsuzai_shinai" "$tmp/work"; rm -rf "$tmp"/work/_*
"$kit/platon_voice_site_build.sh" "$tmp/work" "$platon" "$url" curl 64 >/dev/null 2>"$tmp/log" || { cat "$tmp/log" >&2; exit 1; }
[[ "$(ls "$tmp/work/_site/media" | grep -c '^voice_.*mp3$')" == 36 ]]; ok "page with 36 voices"
first="$(md5sum < "$tmp/work/_platon_voice.zip")"
"$kit/platon_voice_site_build.sh" "$tmp/work" "$platon" "$url" curl 64 >/dev/null 2>"$tmp/log"
grep -q ' 0 to create or overwrite, 36 unchanged' "$tmp/log"; [[ "$first" == "$(md5sum < "$tmp/work/_platon_voice.zip")" ]]; ok "second run reuses the voices and gives the same bytes"
printf '袋小路\tふくろこうじ\n' >> "$tmp/work/readings.tsv"
"$kit/platon_voice_site_build.sh" "$tmp/work" "$platon" "$url" curl 64 >/dev/null 2>"$tmp/log"
grep -qE 'WAV files +: [1-9] to create' "$tmp/log"; ok "a new reading remakes only the affected voices"
kill "$engine"; wait "$engine" 2>/dev/null || true; engine=
status=0; "$kit/platon_voice_site_build.sh" "$tmp/work" "$platon" "$url" curl 64 >/dev/null 2>&1 || status=$?
[[ $status != 0 && -f "$tmp/work/_site/index.html" ]]; ok "a stopped engine is an error and the old page stays"
echo "All tests passed. Next: run platon_voice_site_build.sh with the real engine." >&2
