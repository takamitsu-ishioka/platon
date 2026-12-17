"""Called only from platon_voice_choices_attach.sh. Standard library and ffmpeg."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
NOTE_SPEAKER = "解説"
FIELDS = {"body": "text", "note": "commentary"}


def log(message):
    print(f"{datetime.now(JST):%Y-%m-%d %H:%M:%S} {message}", file=sys.stderr, flush=True)


def main(root, defaults_path, media, bitrate, credit_path):
    root, media = Path(root), Path(media)
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    credit = " ".join(Path(credit_path).read_text(encoding="utf-8-sig").split())
    if not credit:
        raise ValueError(f"{credit_path} is empty")
    voices = sorted(path.parent.name for path in root.glob("*/manifest.json"))
    defaults = dict(line.split("\t") for line in Path(defaults_path).read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.startswith("#"))
    unknown = set(defaults.values()) - set(voices)
    if not voices or unknown:
        raise ValueError(f"voices found: {voices}; defaults without a voice: {sorted(unknown)}")
    files = {}
    for voice in voices:
        for item in json.loads((root / voice / "manifest.json").read_text(encoding="utf-8"))["files"]:
            files[item["event"], item["kind"], voice] = root / voice / item["file"]

    jobs = []
    for number, event in enumerate(data["events"], 1):
        event.pop("audio", None)
        for kind, field in FIELDS.items():
            if field not in event:
                continue
            role = NOTE_SPEAKER if kind == "note" else event["speaker"]
            if role not in defaults:
                raise ValueError(f"no default voice for {role} in {defaults_path}")
            choices = []
            for voice in sorted(voices, key=lambda name: name != defaults[role]):  # the default first
                if (number, kind, voice) not in files:
                    raise ValueError(f"{voice} has no sound for event {number} {kind}; synthesize again")
                name = f"voice_{number:03d}_{kind}_{voices.index(voice) + 1}.mp3"
                choices.append({"voice": voice, "src": f"media/{name}"})
                jobs.append((files[number, kind, voice], media / name))
            event.setdefault("audio", {})[field] = choices
    data["audio_credit"] = credit

    print("--- input ---", f"replay.json : stdin, {len(data['events'])} events", f"voices      : {', '.join(voices)} in {root}",
          *(f"  {role} -> {voice}" for role, voice in defaults.items()), f"credit      : {credit}",
          "--- output ---", f"MP3 files   : {len(jobs)} to create or overwrite in {media}, {bitrate} kbps", "JSON        : stdout", sep="\n", file=sys.stderr)
    media.mkdir(parents=True, exist_ok=True)
    for count, (wav, mp3) in enumerate(jobs, 1):
        log(f"{count}/{len(jobs)} {mp3.name}")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(wav), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                        "-ac", "1", "-c:a", "libmp3lame", "-b:a", f"{bitrate}k", str(mp3)], check=True)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    log(f"Done: {len(jobs)} MP3 files, {sum(mp3.stat().st_size for _, mp3 in jobs) / 1e6:.1f} MB. Next: python3 <platon>/scripts/build.py <this JSON> <new.zip>")


try:
    main(*sys.argv[1:])
except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
    log(f"ERROR: {type(error).__name__}: {error}")
    log("Next: fix the cause above and run again. The JSON on stdout is incomplete; do not use it.")
    sys.exit(1)
