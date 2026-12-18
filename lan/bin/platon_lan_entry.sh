#!/bin/bash
# LAN 用ポートの sshd(ForceCommand)から起動される、外部の質問者の入口(PLATON)。鍵もパスワードも使わない。
# 質問者の名前は自己申告で、クライアントが ~/.ssh/config の SetEnv GHOST_ASKER=<name> で送る
# (sshd 側は AcceptEnv GHOST_ASKER)。名前と期限を検査し、SSH で届いた質問を stdin に直して platon_unix_filter.sh に渡す。
# 答えるのは Ghost(<ghost_ask_path>)。
# 質問は SSH のコマンド部分(SSH_ORIGINAL_COMMAND)から、無ければ stdin から受け取る:
#   ssh ghostdemo "readme の結論は？"
#   cat question.txt | ssh ghostdemo
# ここを通る質問はすべて外部からの質問になる(platon_unix_filter.sh が名前に「ext-」を付け、1回ごとに新しい会話になる)。
# 名前は本人確認ではない: LAN に入れる人なら誰でも、どの名前でも名乗れる(設計上の前提)。
# <expires>(YYYY-MM-DD)を過ぎると質問を受け付けない。入口を「必要な間だけ」開けておくための
# 期限で、消し忘れても期限の翌日には閉じる。延ばすときは platon_lan_sshd_setup.sh を再実行する。
set -euo pipefail

BASENAME="$(basename "$0")"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <ghost_ask_path> <target_dir> <model> <persona_dir> <expires>"
    echo "example: GHOST_ASKER=yamada SSH_ORIGINAL_COMMAND='readme の結論は？' $BASENAME /srv/ghost_shares/ghost/bin/ghost_ask.sh /srv/ghost_shares/demo sonnet /srv/ghost_shares/claude_home 2026-12-31"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

if [ "$#" -ne 5 ]; then
  usage "Wrong number of arguments"
  exit 1
fi
expires="$5"
if [[ ! "$expires" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || ! date -d "$expires" >/dev/null 2>&1; then
  usage "Invalid expires (YYYY-MM-DD): $expires"
  exit 1
fi
if [[ "$(date +%F)" > "$expires" ]]; then
  echo "$BASENAME: this Ghost stopped taking questions after $expires" >&2
  echo "Next: ask the Ghost Server owner whether it should be reopened." >&2
  exit 1
fi

asker_name="${GHOST_ASKER:-}"
if [[ ! "$asker_name" =~ ^[a-z][a-z0-9-]{0,31}$ ]]; then
  echo "$BASENAME: no valid asker name (GHOST_ASKER='$asker_name')" >&2
  echo "Next: add  SetEnv GHOST_ASKER=<your-name>  (lowercase letters, digits, -) to this host in ~/.ssh/config," >&2
  echo "      or rerun platon_lan_client_setup.ps1 with your name." >&2
  exit 1
fi

FILTER="$SCRIPT_DIR/../../scripts/platon_unix_filter.sh"
if [ -n "${SSH_ORIGINAL_COMMAND:-}" ]; then
  exec "$FILTER" "$asker_name" "$1" "$2" "$3" "$4" <<<"$SSH_ORIGINAL_COMMAND"
fi
if [ -t 0 ]; then
  echo "$BASENAME: no question given" >&2
  echo "Next: ssh ... \"<question>\"  or  echo \"<question>\" | ssh ..." >&2
  exit 1
fi
exec "$FILTER" "$asker_name" "$1" "$2" "$3" "$4"
