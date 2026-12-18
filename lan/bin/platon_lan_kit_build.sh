#!/bin/bash
# ghost ask を社員に配るための一式(zip と案内文)を、雛形 client/kit/ と案件ごとの設定 JSON から作る。
# 雛形には固有名詞を入れない。別名・接続先・担当者・題材・質問の例などは設定 JSON にだけ書く
# (書式は client/kit/params.example.json、英語版は params.example.en.json。readme と案内文の言語は
# 設定の lang で選ぶ)。社内 IP などを含む設定 JSON は、この公開 repo ではなく
# 案件側の非公開の場所に置く。
# 出力: <output_dir>/<alias>.zip(準備用・質問用スクリプトと readme)と <output_dir>/<alias>_announcement.md
set -euo pipefail

BASENAME="$(basename "$0")"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <params_json> <output_dir> [--dry-run]"
    echo "example: $BASENAME ghost123.params.json _dist --dry-run"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

dry_run=0
args=()
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    -*) usage "Unknown option: $arg"; exit 1 ;;
    *) args+=("$arg") ;;
  esac
done
if [ "${#args[@]}" -ne 2 ]; then
  usage "Wrong number of arguments"
  exit 1
fi
if [ ! -f "${args[0]}" ]; then
  usage "Not a file: ${args[0]}"
  exit 1
fi

python3 "$SCRIPT_DIR/platon_lan_kit_build.py" "${args[0]}" "${args[1]}" "$dry_run"
