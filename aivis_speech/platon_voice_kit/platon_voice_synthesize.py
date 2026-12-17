"""Called only from platon_voice_synthesize.sh. Standard library only."""
import hashlib
import io
import json
import re
import subprocess
import sys
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit

JST = timezone(timedelta(hours=9))
NOTE_SPEAKER = "解説"
LINE_GAP, PART_GAP, EVENT_GAP = 0.25, 0.6, 0.9  # seconds
RULES_VERSION = 1  # bump when clean() or the gaps change


class Failure(Exception):
    pass


def log(message):
    print(f"{datetime.now(JST):%Y-%m-%d %H:%M:%S} {message}", file=sys.stderr, flush=True)


def read_tsv(path, columns):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != columns:
            raise Failure(f"{path}:{number}: expected {columns} tab-separated columns, got {len(cells)}")
        rows.append(cells)
    return rows


def clean(text, readings):
    """Return the lines to be spoken. The recorded text itself is not changed."""
    for written, reading in readings:
        text = text.replace(written, reading)
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200B-\u200D]", "", text)
    text = re.sub(r"[―—]+", "、", text)
    lines = (re.sub(r"^[・\-\s]+", "", line).strip() for line in text.splitlines())
    return [line for line in lines if re.search(r"\w", line)]


class Engine:
    def __init__(self, url, command):
        self.url, self.command = url.rstrip("/"), command

    def call(self, path, params=None, body=None, post=False):
        url = self.url + path + ("?" + urlencode(params) if params else "")
        # Not "*": curl.exe would expand it to the file names here and contact them as hosts.
        command = [self.command, "-sS", "--fail-with-body", "--noproxy", urlsplit(self.url).hostname, "--connect-timeout", "5", "--max-time", "300"]
        if post:
            command += ["-X", "POST", "-H", "Content-Type: application/json", "--data-binary", "@-"]
        result = subprocess.run(command + [url], input=body or b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            detail = (result.stderr + b" " + result.stdout[:300]).decode("utf-8", "replace").strip()
            raise Failure(f"engine call {path} failed: {detail}")
        return result.stdout

    def speak(self, text, style, speed):
        query = json.loads(self.call("/audio_query", {"speaker": style, "text": text}, post=True))
        query["speedScale"] = speed
        return self.call("/synthesis", {"speaker": style}, json.dumps(query, ensure_ascii=False).encode(), post=True)


def join(chunks):
    """Join [(wav bytes, gap seconds after it)] into one WAV."""
    fmt, frames = None, []
    for data, gap in chunks:
        with wave.open(io.BytesIO(data)) as source:
            current = (source.getnchannels(), source.getsampwidth(), source.getframerate())
            if fmt not in (None, current):
                raise Failure(f"audio formats differ: {fmt} and {current}")
            fmt = current
            frames.append(source.readframes(source.getnframes()))
            frames.append(b"\0" * (fmt[0] * fmt[1] * int(fmt[2] * gap)))
    out = io.BytesIO()
    with wave.open(out, "wb") as target:
        target.setnchannels(fmt[0]); target.setsampwidth(fmt[1]); target.setframerate(fmt[2])
        target.writeframes(b"".join(frames))
    return out.getvalue()


def seconds(data):
    with wave.open(io.BytesIO(data)) as source:
        return source.getnframes() / source.getframerate()


def write(path, data):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def main(argv):
    url, command, voices_path, readings_path, out = argv[:5]
    dry, confirm, out = "--dry-run" in argv[5:], "--confirm" in argv[5:], Path(out)
    events = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))["events"]
    voices = {}
    for speaker, style, speed in read_tsv(voices_path, 3):
        voices[speaker] = None if style == "-" else (int(style), float(speed))
    # Longer written forms first, so that a short one never breaks them.
    readings = sorted(read_tsv(readings_path, 2), key=lambda row: -len(row[0]))

    jobs = []
    for number, event in enumerate(events, 1):
        for kind, speaker, text in (("body", event["speaker"], event["text"]), ("note", NOTE_SPEAKER, event.get("commentary"))):
            if not text:
                continue
            if speaker not in voices:
                raise Failure(f"no voice for speaker: {speaker} (add it to {voices_path})")
            lines = clean(text, readings)
            if voices[speaker] and lines:
                style, speed = voices[speaker]
                key = hashlib.sha256(json.dumps([RULES_VERSION, style, speed, lines], ensure_ascii=False).encode()).hexdigest()
                jobs.append({"event": number, "kind": kind, "speaker": speaker, "file": f"{number:03d}_{kind}.wav", "lines": lines, "style": style, "speed": speed, "key": key})
    if not jobs:
        raise Failure("nothing to speak")

    engine = Engine(url, command)
    version = engine.call("/version").decode("utf-8", "replace").strip()
    known = {style["id"]: f'{speaker["name"]} / {style["name"]}' for speaker in json.loads(engine.call("/speakers")) for style in speaker["styles"]}
    missing = sorted({job["style"] for job in jobs} - known.keys())
    if missing:
        raise Failure(f"style_id not installed in the engine: {missing}")

    manifest_path = out / "manifest.json"
    old = {}
    if manifest_path.exists():
        old = {job["file"]: job["key"] for job in json.loads(manifest_path.read_text(encoding="utf-8"))["files"]}
    todo = [job for job in jobs if old.get(job["file"]) != job["key"] or not (out / job["file"]).exists()]

    print("--- input ---", f"replay.json : stdin, {len(events)} events", f"engine      : {url} via {command}, version {version}",
          f"voices      : {voices_path}", *(f"  {name} -> {known[v[0]]} (id {v[0]}, speed {v[1]})" if v else f"  {name} -> silent" for name, v in voices.items()),
          f"readings    : {readings_path}, {len(readings)} entries", "--- output ---", f"directory   : {out}",
          f"WAV files   : {len(todo)} to create or overwrite, {len(jobs) - len(todo)} unchanged", "also        : all.wav, manifest.json", sep="\n", file=sys.stderr)
    if dry:
        for job in jobs:
            print(job["file"], job["speaker"], " / ".join(job["lines"]), sep="\t")
        log("Dry run: nothing was written. Next: check the text above, then run without --dry-run.")
        return
    if confirm:
        print("Proceed? [y/N] ", end="", file=sys.stderr, flush=True)
        with open("/dev/tty", encoding="utf-8") as terminal:
            if terminal.readline().strip().lower() != "y":
                raise Failure("cancelled by user; nothing was written")

    out.mkdir(parents=True, exist_ok=True)
    done = {name: key for name, key in old.items() if name in {job["file"] for job in jobs}}

    def save_manifest():
        files = [{k: job[k] for k in ("event", "kind", "speaker", "file", "style", "speed", "key")} for job in jobs if done.get(job["file"]) == job["key"]]
        write(manifest_path, json.dumps({"engine_version": version, "files": files}, ensure_ascii=False, indent=2).encode())

    for count, job in enumerate(todo, 1):
        log(f'{count}/{len(todo)} {job["file"]} {known[job["style"]]}')
        chunks = []
        for part, line in enumerate(job["lines"], 1):
            if len(job["lines"]) > 1:
                log(f'{count}/{len(todo)} > {part}/{len(job["lines"])} {job["file"]}')
            chunks.append((engine.speak(line, job["style"], job["speed"]), LINE_GAP))
        write(out / job["file"], join(chunks))
        done[job["file"]] = job["key"]
        save_manifest()  # an interrupted run resumes from here
    save_manifest()

    parts = []
    for index, job in enumerate(jobs):
        last = index + 1 == len(jobs) or jobs[index + 1]["event"] != job["event"]
        parts.append(((out / job["file"]).read_bytes(), EVENT_GAP if last else PART_GAP))
    whole = join(parts)
    write(out / "all.wav", whole)
    for job in jobs:
        print(job["file"], job["speaker"], f'{seconds((out / job["file"]).read_bytes()):.1f}', sep="\t")
    minutes, rest = divmod(round(seconds(whole)), 60)
    log(f"Done: all.wav is {minutes}m{rest:02d}s. Next: play {out / 'all.wav'}, then fix misreadings in {readings_path} and run again.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Failure, OSError, ValueError, KeyError) as error:
        log(f"ERROR: {type(error).__name__}: {error}")
        log("Next: check that the engine is running (open <engine_url>/version in a browser on the same PC). "
            "From WSL use curl.exe. Files already written are kept, so running again resumes.")
        sys.exit(1)
