"""Generate a self-contained PLATON static view from edited JSON (standard library only)."""
import html
import json
import sys
import zipfile
from pathlib import Path
from string import Template
from media import load_images, validate_ref

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def nonempty(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: expected a nonempty string")
    return value


def validate(data):
    required = {"title", "date_label", "summary", "provenance", "decisions", "events"}
    if not isinstance(data, dict) or data.keys() != required:
        raise ValueError(f"root: expected exactly {sorted(required)}")
    for key in required - {"decisions", "events"}:
        nonempty(data[key], key)
    if not isinstance(data["decisions"], list):
        raise ValueError("decisions: expected an array")
    for i, value in enumerate(data["decisions"]):
        nonempty(value, f"decisions[{i}]")
    if not isinstance(data["events"], list) or not data["events"]:
        raise ValueError("events: expected a nonempty array")
    for i, event in enumerate(data["events"]):
        if not isinstance(event, dict) or not {"speaker", "text"} <= event.keys() or event.keys() - {"speaker", "text", "commentary", "images"}:
            raise ValueError(f"events[{i}]: invalid event fields")
        for key, value in event.items():
            if key == "images":
                if not isinstance(value, list):
                    raise ValueError(f"events[{i}].images: expected an array")
                for j, image in enumerate(value):
                    validate_ref(image, f"events[{i}].images[{j}]")
            else:
                nonempty(value, f"events[{i}].{key}")


def serialize(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def render_images(event, image_sources=None):
    images = event.get("images", [])
    if not images:
        return ""
    sources = image_sources or {}
    return '<div class="event-images">' + "".join(
        '<img src="' + html.escape(sources.get(image["src"], image["src"]))
        + '" alt="' + html.escape(image["alt"]) + '">'
        for image in images
    ) + '</div>'


def render(data, image_sources=None):
    esc = html.escape
    memo = []
    for event in data["events"]:
        annotation = ""
        if "commentary" in event:
            annotation = '<h3>解説（追加注釈）</h3><p>' + esc(event["commentary"]) + '</p>'
        memo.append('<section class="turn"><h3>' + esc(event["speaker"]) + '</h3><p>'
                    + esc(event["text"]) + '</p>' + render_images(event, image_sources) + annotation + '</section>')
    decisions = "".join("<li>" + esc(d) + "</li>" for d in data["decisions"])
    if not decisions:
        decisions = "<li>記録なし</li>"
    template = Template((ASSETS / "index.html.template").read_text(encoding="utf-8"))
    return template.substitute(
        page_title=esc("PLATON — " + data["title"]),
        date_label=esc(data["date_label"]), title=esc(data["title"]),
        summary=esc(data["summary"]), provenance=esc(data["provenance"]),
        decisions=decisions, memo="\n".join(memo),
    )


def build(source, output):
    data = json.loads(source.read_text(encoding="utf-8"))
    validate(data)
    media = load_images(data, source.parent)
    entries = {
        "index.html": render(data).encode("utf-8"),
        "replay.json": serialize(data).encode("utf-8"),
        "replay_data.js": ("window.PLATON_EVENTS = " + serialize(data["events"]).rstrip() + ";\n").encode("utf-8"),
        "replay.js": (ASSETS / "replay.js").read_bytes(),
        "style.css": (ASSETS / "style.css").read_bytes(),
    }
    entries.update(sorted(media.items()))
    # Exclusive create; fixed order and timestamp for repeatable output bytes.
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, payload)


def main():
    if len(sys.argv) != 3:
        print("Error: expected input JSON and a new output ZIP path.\nUsage: python3 build.py INPUT.json OUTPUT.zip\nExample: python3 build.py replay.json platon.zip\nGenerates an offline PLATON annotated replay.", file=sys.stderr)
        return 2
    try:
        build(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Error: {exc}. Check input or choose a new output path.", file=sys.stderr)
        return 1
    print(f"Created {sys.argv[2]}. Verify ZIP and open index.html after extraction.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
