# PLATON — 推論の「動くビュー」

[English](README.en.md)  

解説（JibunDev の系の地図）: [https://takamitsu-ishioka.github.io/systems/platon.html](https://takamitsu-ishioka.github.io/systems/platon.html)  
PLATON は、対話や作業のログを文字のまま流し、要所で止めて、フキダシで解説を出す静的な Web ページを作る道具です。  
発言には PNG や SVG の図・画像を同梱でき、再生中と静的な対話メモの両方で表示されます。  
動画も、サーバーも要りません。できたページは、ブラウザで `index.html` を開くだけで動きます。  

JibunDev では、PLATON は**対外の系**（玉ねぎの最外層）全体の名前です。このリポジトリには、2 つの部分があります。  

- **PlatonFileInterface**: ファイルで受け渡す口。JSON から再生ページを作る「対話の再生」（この README の大部分はこの説明）と、質問のファイルを受けて答えのファイルを返す口（下の「ファイルで質問する口」）があります  
- **PlatonUnixFilter**: 質問を stdin で受け、答えを stdout に返す口。答えるのは [Ghost](https://github.com/takamitsu-ishioka/ghost) です（下の「質問の口」）  

- デモ: https://takamitsu-ishioka.github.io/survival-strategy/platon/  
- 生まれた経緯（note の記事）: 「PLATON - 推論の「動くビュー」」  

## 考え方

- PLATON は、推論の過程を見せるためのもの。結論だけでなく、捨てた案、前提が覆った瞬間、引き返した道まで観測できるようにする  
- LLint（自然言語の命題と論理構造を扱う道具）のビューのひとつ。note のような静的な文章は「動かない PLATON」にあたる  
- 責務を分ける。要約・転換点の選択・解説は AI が書く。再生エンジン・見た目・HTML と ZIP の組み立て・データの検査は、固定した部品が受け持つ  

## 使い方

```
python3 scripts/build.py <input.json> <output.zip>   # 静的ページの ZIP を作る
python3 -B scripts/inline.py <input.json>            # インライン再生用の HTML を stdout に出す
```

入力 JSON の形式は [references/exchange.md](references/exchange.md) にあります。Python の標準ライブラリだけで動きます。画像付きの入力では、JSON の隣の `media/` に画像ファイルを置きます。インライン版では画像も埋め込みます。画像を含まない従来の JSON もそのまま使えます。  

## 質問の口（PlatonUnixFilter）

```
echo "readme の結論は？" | scripts/platon_unix_filter.sh <asker_name> <ghost_ask_path> <target_dir> <model> <persona_dir>
```

質問を Ghost（ghost リポジトリの `bin/ghost_ask.sh`）に渡し、答えを stdout に返します。ヒト・AI・プログラムの、どれからも同じように使えます。  
ここを通った質問は、誰のものでも「外からの質問」として扱います。名前は自己申告なので、本人かどうかを確かめられないからです。1 回ごとに新しい会話になり、Ghost は前の質問を憶えません。  

### ファイルで質問する口（PlatonFileInterface の受け）

```
echo "file:///srv/ghost_exchange/question.txt" | scripts/platon_file_interface.sh <exchange_dir> <asker_name> <ghost_ask_path> <target_dir> <model> <persona_dir>
```

受け渡しフォルダー（`<exchange_dir>`）に質問のファイルを置き、その URI を教えると、隣に `question.txt.answer.md` ができ、その URI が stdout に返ります。  

- フォルダーは見張りません。URI を教えられたときだけ動きます。  
- 開くのは、この PC の受け渡しフォルダーの中のファイルだけです（`file://`）。リンクはたどらず、ネットには取りに行きません。  
- 質問は UTF-8 の文章で、100000 バイトまでです。答えのファイルが既にあれば、上書きせずに断ります。  
- Ghost へは `platon_unix_filter.sh` を通して渡すので、外からの質問として扱います。  

### LAN の入口（`lan/`）

同じ LAN の人が、SSH で質問できるようにします（2026-12-18 に Ghost のリポジトリから移しました）。  

- 鍵もパスワードも使いません。LAN 用ポートでは何を送っても `lan/bin/platon_lan_entry.sh` が起動するだけで（sshd の `ForceCommand`）、シェルは得られません。届いた質問は `platon_unix_filter.sh` を通って Ghost に渡ります。  
- 質問者は `~/.ssh/config` の `SetEnv GHOST_ASKER=<名前>` で名乗ります。名前は自己申告で、LAN に入れる人なら誰でも、どの名前でも名乗れます。Ghost に読ませるものを LAN 内に公開してよい場合だけ使ってください。  
- 入口には期限（`<expires>`）があり、過ぎると質問を受け付けません。消し忘れても期限の翌日には閉じます。  
- 答える側（Ghost の読み取り専用ユーザー、公開物、設計者の写し）の準備は、[Ghost の README](https://github.com/takamitsu-ishioka/ghost) の「質問だけする」にあります。  

```bash
# Ghost Server で（1回だけ）: このリポジトリを $HOME の外に置き、reader が実行できるようにする
$ git clone <platon repo> /srv/ghost_shares/platon
$ <ghost>/bin/ghost_reader_user_setup.sh ghost-claude-reader /srv/ghost_shares/platon
$ /srv/ghost_shares/platon/lan/bin/platon_lan_sshd_setup.sh 2222 /srv/ghost_shares/ghost/bin/ghost_ask.sh /srv/ghost_shares/<name> sonnet /srv/ghost_shares/claude_home 2026-12-31 --dry-run
$ /srv/ghost_shares/platon/lan/bin/platon_lan_sshd_setup.sh 2222 /srv/ghost_shares/ghost/bin/ghost_ask.sh /srv/ghost_shares/<name> sonnet /srv/ghost_shares/claude_home 2026-12-31
# WSL2(NAT) なら、出力を管理者 PowerShell に貼る(WSL 再起動のたびに貼り直す)
$ lan/bin/platon_lan_portproxy_print.sh 2222

# 質問者（Windows）: コマンド1つで ~/.ssh/config への追記と試しの質問まで
PS> powershell -ExecutionPolicy Bypass -File lan\client\windows\platon_lan_client_setup.ps1 ghost-yamada 192.168.1.10 2222 yamada

# 質問者: 以後はこれだけ(AI エージェントからも同じ)
PS> ssh ghost-yamada "readme の結論を3行で"
```

以前の Ghost の入口（`/etc/ssh/sshd_config.d/20-ghost-ask-lan.conf`）が残っていると、`platon_lan_sshd_setup.sh` は何もせずに止まります。先に消してください。  

質問する人に配る zip（準備用・質問用スクリプトと readme、Windows と Linux/Mac）と案内文は、雛形 `lan/client/kit/` と案件ごとの設定 JSON から作ります（書式は `lan/client/kit/params.example.json`、英語版は `params.example.en.json`。社内 IP などを含む設定 JSON は、このリポジトリに置かないでください）。  

```bash
$ lan/bin/platon_lan_kit_build.sh <params.json> <output_dir> --dry-run
$ lan/bin/platon_lan_kit_build.sh <params.json> <output_dir>
```

## 構成

このリポジトリの直下が、そのまま ChatGPT のスキルの形になっています。  

| 場所 | 中身 |
|---|---|
| `SKILL.md`、`agents/openai.yaml` | スキルの説明書きと登録情報 |
| `references/` | データの形式（exchange.md）とインライン再生の手順（inline.md） |
| `scripts/` | `build.py`（ZIP を作る。データの検査を含む）、`inline.py`（インライン用 HTML を作る）、`media.py`（画像の検査・読み込み）、`platon_unix_filter.sh`（質問の口）、`platon_file_interface.sh`（ファイルで質問する口） |
| `lan/` | LAN の入口（SSH の設定・入口・質問者に配る一式） |
| `tests/` | 回帰テスト（`python3 -B -m unittest discover -s tests`、任意で `node tests/player_state.js`、`node tests/player_speech.js`、`node tests/player_audio.js`） |
| `assets/` | 固定の再生部品（HTML テンプレート、`replay.js`、`style.css`、アイコン） |
| `aivis_speech/platon_voice_kit/` | 収録音声つきの記録を作る部品（AivisSpeech を使う。再生だけなら不要。[README](aivis_speech/platon_voice_kit/README.md)） |

## 状態

このリポジトリが PLATON の正本です（[AGENTS.md](AGENTS.md)）。ChatGPT のスキルは、ここから作る写しです。  
2026-12-15 に、ChatGPT のスキルの部品を改変せずに移しました。  

操作ボタンは、⏮ で先頭へ戻り、▶／⏸ で続けて流すか一時停止し、その右の ⏩ で早送りし（待ち時間なしで、できるだけ速く。もう一度押すと元の速度に戻る）、❮／❯ で 1 つずつ戻る・進みます。ボタンにマウスを載せると名前が出ます。設定は「解説」と「速度」の 2 つの枠に分かれています。「解説」の枠では、解説を表示するかと、解説が出たら一時停止するかを選べます（2026-12-15 に、オート・セミオート・手動の 3 つのモードをこの形に置き換えました）。  

「読み上げ」の枠では、対話と解説を声で読ませるかと、話し手ごとの声を選べます（最初はオフ）。端末に入っている音声だけを使うので、サーバーも通信も要りません。早送り中は読みません。入力 JSON に収録音声（`audio`、MP3）があれば、端末の音声の代わりにそれを再生します。この場合は声の選択欄を出さず、出典の下に音声のクレジット（`audio_credit`、必須）を表示します。「▶ 声で聞く」を 1 回押すと、設定を選ばなくても最初から最後まで声で流れます。`index.html?embed` を iframe に入れると、再生に要るものだけの小さな形になります（音声のクレジットも隠れるので、埋め込む側のページに書いてください）。収録音声の利用条件は声ごとに違い、このリポジトリの利用条件の対象外です。音声の無い端末では、文字だけで再生します。読み間違いは起こります（例: 「疾風怒濤」を「はやてどとう」）。  

## 利用条件

改変・再配布は自由です。そのときは、クレジット（作者: 山田喜三郎）を残してください（[LICENSE](LICENSE)）。  
