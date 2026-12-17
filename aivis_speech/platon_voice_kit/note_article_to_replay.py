"""Called only from note_article_to_replay.sh."""
import json
import re
import subprocess
import sys
from pathlib import Path
from note_body import blocks, is_hashtags, label

TODO = "要記入"


def main(speakers_path, command, media):
    media = Path(media)
    article = json.load(sys.stdin)["data"]
    if not article.get("body") or article.get("remained_char_num"):
        raise ValueError("the body is empty or cut (paid article?)")
    speakers = {}
    for line in Path(speakers_path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not line.startswith("#"):
            heading, speaker = line.split("\t")
            speakers[heading] = speaker

    events, pictures, speaker = [], [], None
    new = True  # the next text opens a new event

    def add(text, strong=False):
        nonlocal new
        if speaker is None:
            raise ValueError(f"text before the first speaker heading: {text[:30]} (check speakers.tsv)")
        if new or strong:
            events.append({"speaker": speaker, "text": text, **({"strong": True} if strong else {})})
        else:
            events[-1]["text"] += "\n" + text
        new = strong

    def picture(url, name):
        stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(name).stem).strip("_-") or f"image{len(pictures) + 1}"
        used = {Path(path).stem for _, path in pictures}
        while stem in used:
            stem += "_2"
        if not url.split("?")[0].endswith(".png"):
            raise ValueError(f"only PNG pictures are supported: {url}")
        pictures.append((url.split("?")[0], f"media/{stem}.png"))
        return {"src": f"media/{stem}.png", "alt": f"{TODO}: {name}"}

    for block in blocks(article):
        if block[0] == "heading":
            if label(block[1]) in speakers:
                speaker = speakers[label(block[1])]; new = True
            else:
                new = True; add(block[1] + "\n")
        elif block[0] == "image":
            if not events:
                raise ValueError("picture before the first text")
            events[-1].setdefault("images", []).append(picture(block[1], block[2]))
            new = True
        else:
            for text, bold in block[1]:
                if is_hashtags(text):
                    continue
                if text or not new:
                    add(text, bold and bool(text))
    for event in events:
        event["text"] = re.sub(r"\n{3,}", "\n\n", event["text"]).strip("\n")
    events = [event for event in events if event["text"]]
    if article.get("eyecatch"):
        events[0].setdefault("images", []).insert(0, picture(article["eyecatch"], "header"))

    media.mkdir(parents=True, exist_ok=True)
    for number, (url, path) in enumerate(pictures, 1):
        target = media / Path(path).name
        state = "kept" if target.exists() else "downloading"
        print(f"{number}/{len(pictures)} {target} {state}", file=sys.stderr)
        if state == "downloading":
            subprocess.run([command, "-sS", "--fail", "--max-time", "60", "-o", str(target), url], check=True)
    date = article["publish_at"][:10]
    json.dump({
        "title": article["name"], "date_label": f"{date}（note 公開日）", "summary": TODO,
        "provenance": f"出典は note の記事（{article['note_url']} ）。発言は記事の文をプログラムで写したもので、要約していない。再生のために見出しと太字の行で分けた。末尾のハッシュタグは省いた。{TODO}: 解説を付けた者、確認の有無、公開の可否。",
        "decisions": [TODO], "events": events,
    }, sys.stdout, ensure_ascii=False, indent=2)
    print()
    print(f"Done: {len(events)} events. Next: fill every {TODO}, add commentary, then run platon_replay_compare.sh.", file=sys.stderr)


try:
    main(*sys.argv[1:])
except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
    print(f"ERROR: {type(error).__name__}: {error}\nNext: fix the cause and run again. Do not use the JSON on stdout.", file=sys.stderr)
    sys.exit(1)
