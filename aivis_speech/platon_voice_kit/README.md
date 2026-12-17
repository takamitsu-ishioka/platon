# platon_voice_kit — 収録音声つきの PLATON を作る

note の記事を PLATON の記録にし、AivisSpeech の声を付けて、1 つの静的ページに組み立てる部品です。  
「再生」は PLATON 本体の責務、「音声の製造」はこの一式の責務です。再生するだけなら、この一式は要りません。  

## 部品

```
note_article_fetch → note_article_to_replay →（解説などを書く: AI とヒト）→ platon_replay_compare
platon_voice_list →（voices.tsv を書く: ヒト）→ platon_voice_synthesize → platon_voice_attach → PLATON の build.py
```

見る人が役ごとに声を選べるようにするときは、声ごとに全部の台詞を作り、`platon_voice_attach` の代わりに `platon_voice_choices_attach` でまとめます。  

`platon_voice_site_build.sh` は、下の段を順に呼ぶだけのまとめ役です。  
各 `.sh` を無引数で実行すると使い方が出ます。`.py` は直接実行しません。  
AI に任せるのは、場面の割り方の調整、解説、要約、決定事項、画像の説明文だけです。記事の文は、スクリプトが写して照合します。  

## 使い方

AivisSpeech を起動してから実行します。WSL から Windows 側の AivisSpeech を呼ぶときは `curl.exe` を使います。ffmpeg が要ります。  

```
./platon_voice_site_build.sh works/mono_wa_jitsuzai_shinai ../.. http://127.0.0.1:10101 curl.exe 64
```

作品フォルダー（`works/`）に置くもの: `replay.json`、`media/`、`speakers.tsv`（記事の見出しと話し手）、`voices.tsv`（配役）、`readings.tsv`（読み）、`credit.txt`（声のクレジット）。  
生成物（`_` で始まるものと `voice_*.mp3`）は git に入れません。  

`note_article_fetch.sh` は、note の非公開仕様の API を使います。予告なく動かなくなることがあります。  

## テスト

模擬のエンジンを使うので、音は確かめません。ポート 10101 を使うため、AivisSpeech を止めてから実行します。  

```
tests/kit_test.sh ../..
```

## 声の規約

音声ファイルは PLATON の利用条件（改変・再配布は自由）の対象外で、声ごとの規約に従います。公開する前に、原文を読んでください。  

| 声 | 規約 | 注意 |
|---|---|---|
| 銀芽 | [AI声優](https://aiseiyou.com/) | 「AI声優-銀芽」の表記が必須 |
| まお・コハク | [ACML 1.0](https://github.com/Aivis-Project/ACML/blob/master/ACML-1.0.md) | 表記は任意。実在する人物・団体・商品などの批判や、特定の政治的立場への賛否を呼びかける活動などには使えない |
