"""Called only from platon_replay_compare.sh."""
import difflib
import json
import re
import sys
from pathlib import Path
from note_body import blocks, is_hashtags, label


def squeeze(text):
    return re.sub(r"[\s・\u200b]", "", text)


def main(article_path, speakers_path):
    article = json.loads(Path(article_path).read_text(encoding="utf-8"))["data"]
    speakers = dict(line.split("\t") for line in Path(speakers_path).read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.startswith("#"))
    replay = json.load(sys.stdin)
    # Each speaker change is marked, so words moved to the wrong speaker are found too.
    source, speaker = [], None
    for block in blocks(article):
        if block[0] == "heading" and label(block[1]) in speakers:
            speaker = speakers[label(block[1])]
            source.append(f"【{speaker}】")
        elif block[0] == "heading":
            source.append(squeeze(block[1]))
        elif block[0] == "lines":
            source += [squeeze(text) for text, _ in block[1] if not is_hashtags(text)]
    target, speaker = [], None
    for event in replay["events"]:
        if event["speaker"] != speaker:
            speaker = event["speaker"]
            target.append(f"【{speaker}】")
        target.append(squeeze(event["text"]))
    a, b = "".join(source), "".join(target)
    differences = [(kind, a[i:j], b[k:l], a[max(0, i - 12):i]) for kind, i, j, k, l in difflib.SequenceMatcher(None, a, b, False).get_opcodes() if kind != "equal"]
    for row in differences:
        print(*row, sep="\t")
    unfinished = json.dumps(replay, ensure_ascii=False).count("要記入")
    print(f"article {len(a)} characters, replay {len(b)} characters, {len(differences)} differences, {unfinished} unfinished parts", file=sys.stderr)
    if differences or unfinished:
        print("Next: fix the replay JSON (columns: kind, article, replay, text just before) and run again.", file=sys.stderr)
        return 1
    print("Same wording. Next: synthesize the voices or build the page.", file=sys.stderr)
    return 0


try:
    sys.exit(main(*sys.argv[1:]))
except (OSError, ValueError, KeyError) as error:
    print(f"ERROR: {type(error).__name__}: {error}\nNext: check the three inputs.", file=sys.stderr)
    sys.exit(1)
