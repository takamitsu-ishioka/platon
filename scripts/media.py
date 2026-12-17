"""Validate local, inert image and audio references shared by ZIP and inline playback."""
import base64
import re
import zlib
import xml.etree.ElementTree as ET

IMAGE_PATH = re.compile(r"media/[A-Za-z0-9][A-Za-z0-9_-]*\.(png|svg)", re.ASCII)
AUDIO_PATH = re.compile(r"media/[A-Za-z0-9][A-Za-z0-9_-]*\.mp3", re.ASCII)
SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_TAGS = set("svg g defs title desc rect circle ellipse line polyline polygon path text tspan marker linearGradient radialGradient stop clipPath".split())
SVG_ATTRS = set(("id viewBox width height x y x1 y1 x2 y2 cx cy r rx ry d points dx dy "
                 "fill fill-opacity fill-rule stroke stroke-width stroke-opacity stroke-linecap "
                 "stroke-linejoin stroke-dasharray opacity transform font-size font-weight "
                 "font-family text-anchor dominant-baseline letter-spacing preserveAspectRatio "
                 "marker-start marker-mid marker-end markerWidth markerHeight markerUnits "
                 "refX refY orient gradientUnits gradientTransform offset stop-color stop-opacity "
                 "fx fy clip-path clipPathUnits").split())
LOCAL_PAINT = re.compile(r"url\(#[A-Za-z_][A-Za-z0-9_.:-]*\)")


def validate_ref(image, where):
    if not isinstance(image, dict) or image.keys() != {"src", "alt"}:
        raise ValueError(f"{where}: expected exactly src and alt")
    if not isinstance(image["src"], str) or not IMAGE_PATH.fullmatch(image["src"]):
        raise ValueError(f"{where}.src: expected media/NAME.png or media/NAME.svg")
    if not isinstance(image["alt"], str) or not image["alt"].strip():
        raise ValueError(f"{where}.alt: expected nonempty alternative text")


def validate_audio(audio, has_commentary, where):
    if not isinstance(audio, dict) or not audio or audio.keys() - {"text", "commentary"}:
        raise ValueError(f"{where}: expected text and/or commentary")
    if "commentary" in audio and not has_commentary:
        raise ValueError(f"{where}.commentary: the event has no commentary")
    for key, value in audio.items():
        if isinstance(value, list):
            # One recording per voice; the first is the default.
            for choice in value:
                if not isinstance(choice, dict) or choice.keys() != {"voice", "src"} or not isinstance(choice["voice"], str) or not choice["voice"].strip():
                    raise ValueError(f"{where}.{key}: expected objects with voice and src")
            if not value or len({choice["voice"] for choice in value}) != len(value):
                raise ValueError(f"{where}.{key}: expected one or more different voices")
        for src in audio_paths({key: value}):
            if not isinstance(src, str) or not AUDIO_PATH.fullmatch(src):
                raise ValueError(f"{where}.{key}: expected media/NAME.mp3")


def audio_paths(audio):
    return [src for value in audio.values() for src in ([choice["src"] for choice in value] if isinstance(value, list) else [value])]


def validate_svg(payload, where):
    # SVG is used only as an img, never inserted as markup. Also reject active
    # content in the distributed file itself, including external resource links.
    original = payload.decode("utf-8-sig")
    declaration = re.match(r"^<\?xml\s+[^?]*\?>", original)
    if declaration:
        encoding = re.search(r"""encoding\s*=\s*(['"])([^'"]+)\1""", declaration.group())
        if encoding and encoding.group(2).lower() not in {"utf-8", "utf8"}:
            raise ValueError(f"{where}: expected UTF-8 SVG")
    source = original[declaration.end():] if declaration else original
    if re.search(r"<\?\s*|<!\s*(DOCTYPE|ENTITY)", source, re.IGNORECASE):
        raise ValueError(f"{where}: SVG declarations / processing instructions not allowed")
    try:
        root = ET.fromstring(original)
    except ET.ParseError as exc:
        raise ValueError(f"{where}: invalid SVG: {exc}") from exc
    if root.tag != SVG_NS + "svg":
        raise ValueError(f"{where}: expected SVG root in SVG namespace")
    for child in root.iter():
        if not child.tag.startswith(SVG_NS) or child.tag[len(SVG_NS):] not in SVG_TAGS:
            raise ValueError(f"{where}: unsupported SVG element {child.tag}")
        for name, value in child.attrib.items():
            if name not in SVG_ATTRS:
                raise ValueError(f"{where}: unsupported SVG attribute {name}")
            # Only local fragment paint/marker references; no CSS, href, script,
            # foreignObject, data URLs, external fonts or remote references.
            if "url" in value.lower() and not LOCAL_PAINT.fullmatch(value):
                raise ValueError(f"{where}: external or unsupported SVG URL")
            if "\\" in value:
                raise ValueError(f"{where}: escaped SVG attribute not allowed")


def validate_png(payload, where):
    """Check the container structure and chunk CRCs without decoding pixels."""
    if not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"{where}: invalid PNG signature")
    offset = 8
    seen_data = False
    while offset + 12 <= len(payload):
        size = int.from_bytes(payload[offset:offset + 4], "big")
        kind = payload[offset + 4:offset + 8]
        end = offset + 12 + size
        if end > len(payload):
            break
        body = payload[offset + 8:end - 4]
        crc = int.from_bytes(payload[end - 4:end], "big")
        if zlib.crc32(kind + body) != crc:
            raise ValueError(f"{where}: invalid PNG chunk CRC")
        if offset == 8:
            if (kind != b"IHDR" or size != 13 or
                    not int.from_bytes(body[:4], "big") or not int.from_bytes(body[4:8], "big")):
                raise ValueError(f"{where}: invalid PNG header")
        elif kind == b"IHDR":
            raise ValueError(f"{where}: duplicate PNG header")
        if kind == b"IDAT":
            seen_data = True
        if kind == b"IEND":
            if not size and seen_data and end == len(payload):
                return
            break
        offset = end
    raise ValueError(f"{where}: incomplete or invalid PNG container")


def load_images(data, root):
    """Read each referenced file once; disallow paths outside the input's media/."""
    payloads = {}
    root = root.resolve()
    groups = [event.get("images", []) for event in data["events"]]
    if "card" in data:
        groups.append([data["card"]["image"]])
    for group in groups:
        for image in group:
            src = image["src"]
            if src in payloads:
                continue
            path = root / src
            if path.parent.is_symlink() or path.is_symlink():
                raise ValueError(f"{src}: symbolic links are not allowed")
            if not path.is_file():
                raise OSError(f"{src}: expected a regular image file")
            payload = path.read_bytes()
            if src.endswith(".svg"):
                validate_svg(payload, src)
            else:
                validate_png(payload, src)
            payloads[src] = payload
    return payloads


def load_audio(data, root):
    """Read each referenced MP3 once; checks the signature, does not decode the sound."""
    payloads = {}
    root = root.resolve()
    for src in (src for event in data["events"] for src in audio_paths(event.get("audio", {}))):
        path = root / src
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError(f"{src}: symbolic links are not allowed")
        if not path.is_file():
            raise OSError(f"{src}: expected a regular audio file")
        payload = path.read_bytes()
        if not (payload[:3] == b"ID3" or (len(payload) > 3 and payload[0] == 0xFF and payload[1] & 0xE6 == 0xE2)):
            raise ValueError(f"{src}: invalid MP3 signature")
        payloads[src] = payload
    return payloads


def inline_audio(payloads):
    return {src: "data:audio/mpeg;base64," + base64.b64encode(payload).decode("ascii") for src, payload in payloads.items()}


def inline_sources(payloads):
    return {
        src: "data:image/" + ("svg+xml" if src.endswith(".svg") else "png")
        + ";base64," + base64.b64encode(payload).decode("ascii")
        for src, payload in payloads.items()
    }
