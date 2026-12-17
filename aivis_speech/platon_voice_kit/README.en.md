# platon_voice_kit — Building a PLATON with Recorded Audio

A set of parts that turns a note article into a PLATON record, adds AivisSpeech voices to it, and assembles it into a single static page.  
"Playback" is the responsibility of PLATON itself, and "audio production" is the responsibility of this kit. If you only want to play it back, you don't need this kit.  

## Parts

```
note_article_fetch → note_article_to_replay → (write commentary, etc.: AI and humans) → platon_replay_compare
platon_voice_list → (write voices.tsv: humans) → platon_voice_synthesize → platon_voice_attach → PLATON's build.py
```

To let the viewer choose a voice for each role, synthesize every line with every voice, and bundle them with `platon_voice_choices_attach` instead of `platon_voice_attach`.  

`platon_voice_site_build.sh` is just a wrapper that calls the steps in the lower row in order.  
Run any `.sh` with no arguments to see its usage. Do not run the `.py` files directly.  
The only things left to the AI are adjusting how scenes are split, commentary, summaries, decisions, and image descriptions. The article text is copied and verified by the scripts.  

## Usage

Start AivisSpeech before running. To call AivisSpeech on the Windows side from WSL, use `curl.exe`. ffmpeg is required.  

```
./platon_voice_site_build.sh works/mono_wa_jitsuzai_shinai ../.. http://127.0.0.1:10101 curl.exe 64
```

What goes in a work folder (`works/`): `replay.json`, `media/`, `speakers.tsv` (article headings and speakers), `voices.tsv` (casting), `readings.tsv` (readings), and `credit.txt` (voice credits).  
Generated files (those starting with `_`, and `voice_*.mp3`) are not committed to git.  

`note_article_fetch.sh` uses note's undocumented API. It may stop working without notice.  

## Tests

The tests use a mock engine, so they do not check the sound. Because they use port 10101, stop AivisSpeech before running them.  

```
tests/kit_test.sh ../..
```

## Voice Terms

Audio files are not covered by PLATON's terms of use (free to modify and redistribute); they are subject to the terms of each voice. Read the original terms before publishing.  

| Voice | Terms | Notes |
|---|---|---|
| 銀芽 | [AI声優](https://aiseiyou.com/) | The credit "AI声優-銀芽" is required |
| まお・コハク | [ACML 1.0](https://github.com/Aivis-Project/ACML/blob/master/ACML-1.0.md) | Credit is optional. Cannot be used for criticism of real people, organizations, products, etc., or for activities such as calling for support of or opposition to a particular political position |
