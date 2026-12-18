#!/bin/bash
# WSL2(NAT)上の PLATON の LAN 用ポートへ LAN から届くよう、Windows 側で実行するコマンドを stdout に出す。
# 実行はしない。出力を管理者 PowerShell に貼り付けて実行する。
# 内容: netsh portproxy(Windows の <port> → WSL の現在の IP:<port>)と、
# 受信 <port> を LocalSubnet(同じ LAN)からだけ許可するファイアウォール規則。
# WSL の IP は再起動のたびに変わるので、再起動後はこのスクリプトを再実行して貼り直す。
set -euo pipefail

BASENAME="$(basename "$0")"

usage() {
  {
    echo "$BASENAME: $1"
    echo "usage: $BASENAME <port>"
    echo "example: $BASENAME 2222"
    echo
    awk 'NR>1 && /^#/{sub(/^# ?/,""); print; next} NR>1{exit}' "$0"
  } >&2
}

if [ "$#" -ne 1 ]; then
  usage "Wrong number of arguments"
  exit 1
fi
port="$1"
if [[ ! "$port" =~ ^[0-9]+$ ]] || [ "$port" -lt 1024 ] || [ "$port" -gt 65535 ]; then
  usage "Invalid port: $port"
  exit 1
fi

wsl_ip="$(ip -4 -o addr show eth0 2>/dev/null | awk '{print $4}' | cut -d/ -f1)"
if [ -z "$wsl_ip" ]; then
  echo "$BASENAME: could not determine the WSL IP (eth0)" >&2
  echo "Next: check 'ip -4 addr' and networking mode (mirrored mode does not need portproxy)." >&2
  exit 1
fi
rule="Ghost ask $port (LAN only)"

cat <<EOF
netsh interface portproxy delete v4tov4 listenport=$port listenaddress=0.0.0.0
netsh interface portproxy add v4tov4 listenport=$port listenaddress=0.0.0.0 connectport=$port connectaddress=$wsl_ip
netsh interface portproxy show v4tov4
if (-not (Get-NetFirewallRule -DisplayName "$rule" -ErrorAction SilentlyContinue)) { New-NetFirewallRule -DisplayName "$rule" -Direction Inbound -Protocol TCP -LocalPort $port -RemoteAddress LocalSubnet -Action Allow }
Get-NetFirewallRule -DisplayName "$rule" | Get-NetFirewallAddressFilter
EOF

{
  echo "$BASENAME: WSL IP is $wsl_ip"
  echo "Next: paste the lines above into an administrator PowerShell on Windows."
  echo "      Askers connect to <Windows LAN IP>:$port (ipconfig on Windows shows it)."
} >&2
