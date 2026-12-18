"""Build the ghost ask client kit (zip) and its announcement from templates.

Called only from platon_lan_kit_build.sh, which validates the arguments.
Arguments: <params_json> <output_dir> <dry_run 0|1>

Templates live in client/kit/ of this repo and carry no proper nouns; the
readme and the announcement come in Japanese and English (params "lang"); every
instance-specific value (alias, server, owner, subject, examples, ...) comes
from <params_json>. A template may only use {{key}} for keys listed in
REQUIRED (plus the derived examples_md); an unknown or missing key stops
the build, so a template and a params file cannot silently drift apart.

Outputs:
  <output_dir>/<alias>.zip              <alias>/readme.md, <alias>/Windows/<alias>{setup,ask}.ps1,
                                         <alias>/Linux_Mac/<alias>{setup,ask}.sh (mode 755)
  <output_dir>/<alias>_announcement.md   the post to attach the zip to
"""
import json
import re
import sys
import time
import zipfile
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent.parent / "client" / "kit"
REQUIRED = {
    "lang": r"^(ja|en)$",
    "alias": r"^[a-z][a-z0-9-]{0,31}$",
    "display_name": r".+",
    "server": r"^[A-Za-z0-9.:-]+$",
    "port": r"^[0-9]{4,5}$",
    "reader_user": r"^[a-z][a-z0-9-]{0,31}$",
    "owner_ja": r".+",
    "owner_en": r"^[A-Za-z][A-Za-z .-]*$",
    "subject": r".+",
    "material": r".+",
    "topic": r".+",
    "name_example": r"^[a-z][a-z0-9-]{0,31}$",
    "about_url": r"^https?://\S+$",
    "announcement_title": r".+",
    "announcement_lead": r".+",
    "context": r".+",
}
PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")


def log(message: str) -> None:
    print(time.strftime("%Y-%m-%dT%H:%M:%S%z ") + message, file=sys.stderr)


def fail(message: str, next_step: str) -> None:
    log(message)
    log("Next: " + next_step)
    sys.exit(1)


def load_params(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"cannot read {path}: {e}", f"fix it; see {KIT_DIR / 'params.example.json'}.")
    values = {}
    for key, pattern in REQUIRED.items():
        if key not in raw:
            fail(f"{path}: missing key '{key}'", f"add it; see {KIT_DIR / 'params.example.json'}.")
        value = str(raw[key])
        if not re.fullmatch(pattern, value, re.S):
            fail(f"{path}: invalid {key}: {value!r} (must match {pattern})", "fix the value.")
        values[key] = value
    examples = raw.get("examples")
    if not isinstance(examples, list) or not examples or not all(isinstance(e, str) and e for e in examples):
        fail(f"{path}: 'examples' must be a non-empty list of strings", "add example questions.")
    values["examples_md"] = "\n".join("- " + e for e in examples)
    extra = set(raw) - set(REQUIRED) - {"examples"}
    if extra:
        fail(f"{path}: unknown keys {sorted(extra)}", "remove them (or add them to the templates and REQUIRED).")
    return values


def render(template: Path, values: dict) -> str:
    text = template.read_text(encoding="utf-8")
    unknown = sorted(set(PLACEHOLDER.findall(text)) - set(values))
    if unknown:
        fail(f"{template}: unknown placeholders {unknown}", "add them to REQUIRED and the params file.")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], text)


def main() -> None:
    params_path = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    dry_run = sys.argv[3] == "1"
    values = load_params(params_path)
    alias = values["alias"]

    # (template, path in zip, kind)
    members = [
        (f"readme.{values['lang']}.md.tmpl", f"{alias}/readme.md", "md"),
        ("Windows/setup.ps1.tmpl", f"{alias}/Windows/{alias}setup.ps1", "ps1"),
        ("Windows/ask.ps1.tmpl", f"{alias}/Windows/{alias}ask.ps1", "ps1"),
        ("Linux_Mac/setup.sh.tmpl", f"{alias}/Linux_Mac/{alias}setup.sh", "sh"),
        ("Linux_Mac/ask.sh.tmpl", f"{alias}/Linux_Mac/{alias}ask.sh", "sh"),
    ]
    zip_path = out_dir / f"{alias}.zip"
    announcement_path = out_dir / f"{alias}_announcement.md"

    print("[input]", file=sys.stderr)
    print(f"  params:    {params_path}", file=sys.stderr)
    print(f"  templates: {KIT_DIR}", file=sys.stderr)
    print("[output]", file=sys.stderr)
    for p in (zip_path, announcement_path):
        print(f"  {p} {'(overwrite)' if p.exists() else '(new)'}", file=sys.stderr)
    for _, arcname, _ in members:
        print(f"    zip: {arcname}", file=sys.stderr)

    rendered = [(arcname, kind, render(KIT_DIR / tmpl, values)) for tmpl, arcname, kind in members]
    announcement = render(KIT_DIR / f"announcement.{values['lang']}.md.tmpl", values)

    if dry_run:
        log("--dry-run, not writing anything")
        log("Next: run the same command without --dry-run.")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = zip_path.with_name(zip_path.name + ".tmp")
    now = time.localtime()[:6]
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for arcname, kind, text in rendered:
            if kind == "ps1":
                # Windows PowerShell 5.1 は BOM が無いと UTF-8 の日本語を読めない
                data = ("﻿" + text.replace("\r\n", "\n").replace("\n", "\r\n")).encode("utf-8")
            else:
                data = text.encode("utf-8")
            info = zipfile.ZipInfo(arcname, date_time=now)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100000 | (0o755 if kind == "sh" else 0o644)) << 16
            info.flag_bits |= 0x800  # UTF-8 file names
            z.writestr(info, data)
    tmp.replace(zip_path)
    announcement_path.write_text(announcement, encoding="utf-8")
    log(f"wrote {zip_path} ({zip_path.stat().st_size} bytes) and {announcement_path}")
    log(f"Next: post {announcement_path.name} with {zip_path.name} attached.")


if __name__ == "__main__":
    main()
