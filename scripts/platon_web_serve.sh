#!/bin/bash
# 公開用の入口（PLATON の対外の殻）: HTTP の POST /ask で質問を受け、回数の上限を数え、答える部品に渡す。
# 受けるのは 127.0.0.1:<port> だけ。インターネットからは、TLS を受け持つ前段（同じ機械）を通して届ける。
# 回数は 1 人（IP アドレス）1 日 <per_ip_limit> 問、全体で 1 日 <total_limit> 問（日付は JST）。IP は保存せず、その日だけの塩で混ぜて数える。
# 答える部品（<answer_command> 以降）には、質問を stdin で渡し、引数の後ろに会話の番号（ext-…）と名前を足す。例: ghost リポジトリの bin/ghost_public_answer.sh
#   その終了コード 3（残高不足）を見たら受け付けを止め、<notify_command> "<知らせ>" で作者に 1 度だけ知らせる。10 分後の最初の質問で、もう一度試す。
# 質問と答えは残さない。stderr に、断った理由と、使ったトークン・費用の概算だけを書く。
set -euo pipefail

BASENAME="$(basename "$0")"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <port> <allowed_origin> <per_ip_limit> <total_limit> <notify_command> <answer_command> [answer_args...]"
    echo "example: $BASENAME 8787 https://jibundev.starship.jp 10 30 ~/bin/ntfy/ntfy_notification_send.sh ~/ghost/bin/ghost_public_answer.sh ~/.ghost_constitution ~/ghost_material claude-sonnet-5-5 ~/ghost_conversations"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

if [ "$#" -lt 6 ]; then
  usage "Too few arguments"
  exit 1
fi
for n in "$1" "$3" "$4"; do
  case "$n" in ''|*[!0-9]*) usage "Not a number: $n"; exit 1 ;; esac
done
case "$2" in https://*|http://localhost:*|http://127.0.0.1:*) ;; *) usage "allowed_origin must be https:// (or http://localhost:<port> for tests): $2"; exit 1 ;; esac
if [ ! -x "$5" ]; then usage "notify_command is not executable: $5"; exit 1; fi
if [ ! -x "$6" ]; then usage "answer_command is not executable: $6"; exit 1; fi

exec python3 -I "$SCRIPT_DIR/platon_web_serve.py" "$@"
