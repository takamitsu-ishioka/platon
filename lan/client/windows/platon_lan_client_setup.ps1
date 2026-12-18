# Ghost ask の質問者(社員)側の準備を一度に行う。Windows 10/11 の標準 OpenSSH クライアントを使う。
# 鍵の生成も、管理者への公開鍵の送付も要らない(LAN 内の入口は名乗るだけで使える)。
# 1) ~/.ssh/config に Host <HostAlias> を書く。名前は SetEnv GHOST_ASKER=<AskerName> で毎回名乗る
#    このスクリプトが書いたブロック(目印のコメント付き)なら置き換える。目印の無い手書きの
#    Host <HostAlias> があれば何も変えずに止まる
# 2) 試しに1つ質問して、答えが返ることを確かめる
# 以後は  ssh <HostAlias> "質問"  だけで Ghost に質問できる(AI エージェントからも同じ)
# 管理者権限は不要。自分の ~/.ssh/config 以外は変更しない。
[CmdletBinding()]
param(
    [Parameter(Position = 0, Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]*$')]
    [string]$HostAlias,

    [Parameter(Position = 1, Mandatory = $true)]
    [string]$ServerAddress,

    [Parameter(Position = 2, Mandatory = $true)]
    [ValidateRange(1024, 65535)]
    [int]$Port,

    [Parameter(Position = 3, Mandatory = $true)]
    [ValidateScript({ $_ -cmatch '^[a-z][a-z0-9-]{0,31}$' })]
    [string]$AskerName,

    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$scriptName = Split-Path -Leaf $PSCommandPath
$sshDir = Join-Path $HOME ".ssh"
$configPath = Join-Path $sshDir "config"
$readerUser = "ghost-claude-reader"
$beginMark = "# >>> ghost-ask $HostAlias (written by $scriptName)"
$endMark = "# <<< ghost-ask $HostAlias"

function Write-Err([string]$m) { [Console]::Error.WriteLine($m) }

# Git for Windows や MSYS2 の ssh.exe が PATH の先にあると、別の config を読んだり動かなかったりする。
# Windows 標準の OpenSSH があればそれを使う
$builtinSsh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
if (Test-Path $builtinSsh) {
    $ssh = Get-Command $builtinSsh
} else {
    $ssh = Get-Command ssh.exe -ErrorAction SilentlyContinue
}
if (-not $ssh) {
    Write-Err "${scriptName}: OpenSSH client (ssh.exe) not found"
    Write-Err "Next: Settings > System > Optional features > add 'OpenSSH Client', then rerun."
    exit 1
}

$configText = ""
if (Test-Path $configPath) { $configText = [System.IO.File]::ReadAllText($configPath) }
$ownBlock = "(?s)\r?\n?" + [regex]::Escape($beginMark) + ".*?" + [regex]::Escape($endMark) + "\r?\n?"
$hasOwnBlock = $configText -match $ownBlock
$withoutOwn = [regex]::Replace($configText, $ownBlock, "`n")
if ($withoutOwn -match "(?m)^\s*Host\s+$([regex]::Escape($HostAlias))\s*$") {
    Write-Err "${scriptName}: $configPath already has a hand-written 'Host $HostAlias'"
    Write-Err "Next: delete that Host block (or pick another alias), then rerun."
    exit 1
}

$block = @"
$beginMark
Host $HostAlias
    HostName $ServerAddress
    Port $Port
    User $readerUser
    SetEnv GHOST_ASKER=$AskerName
    PubkeyAuthentication no
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    RequestTTY no
    StrictHostKeyChecking accept-new
$endMark
"@

Write-Err "[input]"
Write-Err "  host alias: $HostAlias"
Write-Err "  server:     ${ServerAddress}:$Port (user $readerUser, no key, no password)"
Write-Err "  your name:  $AskerName (sent with every question; anyone can claim any name)"
Write-Err "[output]"
Write-Err ("  ssh config: $configPath " + $(if ($hasOwnBlock) { "(replace Host $HostAlias)" } else { "(append Host $HostAlias)" }))
Write-Err "  test:       $($ssh.Source) $HostAlias `"ping`" (one question, recorded under $AskerName)"
Write-Err "  block:"
$block -split "`n" | ForEach-Object { Write-Err ("    | " + $_.TrimEnd("`r")) }

if ($DryRun) {
    Write-Err "${scriptName}: -DryRun, not making changes"
    Write-Err "Next: run the same command without -DryRun."
    exit 0
}

if (-not (Test-Path $sshDir)) { New-Item -ItemType Directory -Path $sshDir | Out-Null }
$newText = $withoutOwn.TrimEnd("`r", "`n")
if ($newText.Length -gt 0) { $newText += "`n`n" }
$newText += ($block -replace "`r`n", "`n") + "`n"
# OpenSSH は BOM 付き UTF-8 の config を読めないので、BOM なしで書く
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($configPath, $newText, $utf8NoBom)

Write-Err ""
Write-Err "Testing: ssh $HostAlias `"ping`""
& $ssh.Source $HostAlias "ping: reply in one short line"
if ($LASTEXITCODE -ne 0) {
    Write-Err "${scriptName}: the test question failed (exit $LASTEXITCODE)"
    Write-Err "Next: check that you are on the office LAN, then tell the Ghost Server owner the message above."
    exit 1
}
Write-Err ""
Write-Err "Ready. Ask like this (you or your AI agent):"
Write-Err "  ssh $HostAlias `"readme の結論を3行で`""
Write-Err "If Japanese is garbled, run once per console:  chcp 65001"
