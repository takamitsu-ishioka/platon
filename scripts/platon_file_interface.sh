#!/usr/bin/env bash
# 質問のファイルの URI を stdin で受け、中身を Ghost に渡し、答えのファイルを置いて、その URI を stdout に返す口（PlatonFileInterface の受け）。
# 情報処理主体（ヒト・AI・決定論機械）は、受け渡しフォルダー <exchange_dir> に質問のファイルを置き、その URI をここに教える。フォルダーは見張らない。
# 受け付ける URI は file:///… だけで、<exchange_dir> の中の普通のファイルだけを開く。リンクはたどらない。ネットには取りに行かない。
# 質問は UTF-8 の文章で 100000 バイトまで。答えは質問の隣に <質問のファイル名>.answer.md として置く。既にあれば、上書きせず、Ghost にも聞かない。
# Ghost には platon_unix_filter.sh を通して渡すので、外からの質問として扱われ、1 回ごとに新しい会話になる。名前は自己申告。
# Ghost のメッセージは stderr。Ghost が失敗したら、答えのファイルは置かず、その終了コードを返す。
set -euo pipefail

BASENAME="$(basename "$0")"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <exchange_dir> <asker_name> <ghost_ask_path> <target_dir> <model> <persona_dir>"
    echo "example: echo 'file:///srv/ghost_exchange/question.txt' | $BASENAME /srv/ghost_exchange yamada ~/ghost/bin/ghost_ask.sh /srv/ghost_shares/demo sonnet /srv/ghost_shares/claude_home"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

if [ "$#" -ne 6 ]; then usage "Wrong number of arguments"; exit 1; fi
if [ ! -d "$1" ]; then usage "Not a directory: $1"; exit 1; fi
if [ -t 0 ]; then usage "No URI on stdin"; exit 1; fi

exec python3 -I -B "$SCRIPT_DIR/platon_file_interface.py" "$SCRIPT_DIR/platon_unix_filter.sh" "$@"
