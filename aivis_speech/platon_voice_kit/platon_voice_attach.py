"""Called only from platon_voice_attach.sh. Standard library and ffmpeg."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
KINDS = {"body": ("text", "text"), "note": ("commentary", "commentary")}


class Failure(Exception):
    pass


def log(message):
    print(f"{datetime.now(JST):%Y-%m-%d %H:%M:%S} {message}", file=sys.stderr, flush=True)


def main(argv):
    voice, media, bitrate, credit_path = Path(argv[0]), Path(argv[1]), argv[2], argv[3]
    dry, confirm = "--dry-run" in argv[4:], "--confirm" in argv[4:]
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    credit = " ".join(Path(credit_path).read_text(encoding="utf-8-sig").split())
    if not credit:
        raise Failure(f"{credit_path} is empty")
    files = json.loads((voice / "manifest.json").read_text(encoding="utf-8"))["files"]
    events = data["events"]
    for event in events:
        event.pop("audio", None)

    jobs = []
    for item in files:
        field, key = KINDS[item["kind"]]
        if item["event"] > len(events) or field not in events[item["event"] - 1]:
            raise Failure(f'{item["file"]} has no matching event; synthesize again from this JSON')
        event = events[item["event"] - 1]
        if item["kind"] == "body" and event["speaker"] != item["speaker"]:
            raise Failure(f'{item["file"]}: speaker differs from the JSON; synthesize again')
        name = f'voice_{Path(item["file"]).stem}.mp3'
        event.setdefault("audio", {})[key] = f"media/{name}"
        jobs.append((voice / item["file"], media / name))
    silent = [str(n) for n, event in enumerate(events, 1) if "text" not in event.get("audio", {})]
    data["audio_credit"] = credit

    print("--- input ---", f"replay.json : stdin, {len(events)} events", f"WAV files   : {len(jobs)} in {voice}", f"credit      : {credit}",
          "--- output ---", f"MP3 files   : {len(jobs)} to create or overwrite in {media}, {bitrate} kbps", "JSON        : stdout",
          f"no body audio: events {', '.join(silent) or 'none'}", sep="\n", file=sys.stderr)
    if dry:
        log("Dry run: nothing was written. Next: run without --dry-run.")
        return
    if confirm:
        print("Proceed? [y/N] ", end="", file=sys.stderr, flush=True)
        with open("/dev/tty", encoding="utf-8") as terminal:
            if terminal.readline().strip().lower() != "y":
                raise Failure("cancelled by user; nothing was written")

    media.mkdir(parents=True, exist_ok=True)
    for count, (wav, mp3) in enumerate(jobs, 1):
        log(f"{count}/{len(jobs)} {mp3.name}")
        result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(wav), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                                 "-ac", "1", "-c:a", "libmp3lame", "-b:a", f"{bitrate}k", str(mp3)], stderr=subprocess.PIPE)
        if result.returncode:
            raise Failure(f"ffmpeg failed on {wav}: {result.stderr.decode('utf-8', 'replace').strip()}")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    size = sum(mp3.stat().st_size for _, mp3 in jobs) / 1e6
    log(f"Done: {len(jobs)} MP3 files, {size:.1f} MB. Next: python3 <platon>/scripts/build.py <this JSON> <new.zip>")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Failure, OSError, ValueError, KeyError) as error:
        log(f"ERROR: {type(error).__name__}: {error}")
        log("Next: fix the cause above and run again. The JSON on stdout is incomplete; do not use it.")
        sys.exit(1)
