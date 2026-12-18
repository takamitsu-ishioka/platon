#!/usr/bin/env bash
# 質問を stdin で受け、Ghost に渡し、答えを stdout に返す口（PlatonUnixFilter）。Ghost のメッセージは stderr、終了コードは Ghost のもの。
# 受け持つのは出入口の形だけで、質問に答えるのは Ghost（ghost リポジトリの bin/ghost_ask.sh）。
# 相手はヒト・AI・決定論機械を区別しない。内部の主体も使えるが、ここを通った質問はすべて外からの質問として扱う。
# 名前は自己申告で、本人確認ではない。Ghost には頭に「ext-」を付けて渡すので、どの名前を名乗っても内部の会話には入れない。
# 外からの質問は 1 回ごとに新しい会話になる（Ghost は前の質問を憶えない）。続きを聞くときは、前の問答を質問に含める。
set -euo pipefail

BASENAME="$(basename "$0")"
usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <asker_name> <ghost_ask_path> <target_dir> <model> <persona_dir>"
    echo "example: echo 'readme の結論は？' | $BASENAME yamada ~/ghost/bin/ghost_ask.sh /srv/ghost_shares/demo sonnet /srv/ghost_shares/claude_home"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

if [ "$#" -ne 5 ]; then usage "Wrong number of arguments"; exit 1; fi
if [[ ! "$1" =~ ^[a-z][a-z0-9-]{0,31}$ ]]; then usage "Invalid asker_name (lowercase letters, digits, -): $1"; exit 1; fi
if [ ! -f "$2" ] || [ ! -x "$2" ]; then usage "Not an executable file: $2"; exit 1; fi
if [ -t 0 ]; then usage "No question on stdin"; exit 1; fi

exec "$2" "ext-$1" "$3" "$4" "$5"
