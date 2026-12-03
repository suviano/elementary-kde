"""Phase 5: build elementary's cursors as a Plasma 6 cursor theme.

Output (a theme of its own, chosen in System Settings > Cursors):
  cursors_scalable/  SVG cursors + metadata.json, used by KWin on Wayland
  cursors/           Xcursor files for X11 and XWayland apps, rendered here
                     with QtSvg (the renderer KWin uses for SVG cursors)
  index.theme

Every cursor name Breeze ships is provided: elementary's own cursor where one
fits, otherwise a link to Breeze's (pencil, color picker, arrows...).
"""
import json
import os
import re
import shutil
import struct
from pathlib import Path
from typing import TypedDict, cast

# Breeze canonical cursors that elementary draws under another name.
BREEZE_TO_ELEMENTARY = {
    "bottom_left_corner": "nesw-resize", "top_right_corner": "nesw-resize",
    "size_bdiag": "nesw-resize",
    "bottom_right_corner": "nwse-resize", "top_left_corner": "nwse-resize",
    "size_fdiag": "nwse-resize",
    "bottom_side": "ns-resize", "top_side": "ns-resize", "size_ver": "ns-resize",
    "left_side": "ew-resize", "right_side": "ew-resize", "size_hor": "ew-resize",
    "dnd-no-drop": "no-drop",
    "openhand": "grab",
}

XCURSOR_MAGIC = b"Xcur"
XCURSOR_IMAGE = 0xFFFD0002

Frame = tuple[int, int, int, str, int]  # size, xhot, yhot, svg stem, delay
Image = tuple[int, int, int, int, bytes]  # nominal size, xhot, yhot, delay, pixels


class MetadataFrame(TypedDict):
    """The part of a cursors_scalable metadata.json entry used here."""
    filename: str


def meson_aliases(meson_build: Path) -> dict[str, str]:
    """alias name -> elementary cursor, from cursors/meson.build."""
    text = Path(meson_build).read_text(encoding="utf-8")
    aliases: dict[str, str] = {}
    for m in re.finditer(r"links \+= \[\[\s*'([^']+)',\s*\[(.*?)\]\s*\]\]", text, re.DOTALL):
        names: list[str] = re.findall(r"'([^']+)'", m.group(2))
        for name in names:
            aliases[name] = m.group(1)
    return aliases


def fix_metadata(cursor_dir: Path) -> int:
    """elementary's progress/wait metadata names "progress-01.svg" while the
    files are "progress_01.svg"; point each frame at the file that exists."""
    meta_path = cursor_dir / "metadata.json"
    meta = cast(list[MetadataFrame], json.loads(meta_path.read_text(encoding="utf-8")))
    files = {p.name for p in cursor_dir.glob("*.svg")}
    fixed = 0
    for frame in meta:
        if frame["filename"] not in files:
            alt = frame["filename"].replace("-", "_")
            if alt not in files:
                raise FileNotFoundError(f"{cursor_dir.name}: no file for {frame['filename']}")
            frame["filename"] = alt
            fixed += 1
    if fixed:
        _ = meta_path.write_text(json.dumps(meta, indent=4) + "\n", encoding="utf-8")
    return fixed


def read_in(in_file: Path) -> list[Frame]:
    """xcursorgen config: lines of 'size xhot yhot path [delay]'."""
    frames: list[Frame] = []
    for line in Path(in_file).read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 4:
            size, xhot, yhot = map(int, parts[:3])
            delay = int(parts[4]) if len(parts) > 4 else 0
            frames.append((size, xhot, yhot, Path(parts[3]).stem, delay))
    return frames


def render(svg_path: Path, size: int) -> bytes:
    """Premultiplied ARGB pixels (little-endian uint32 rows) of an SVG at size."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise ValueError(f"QtSvg cannot read {svg_path}")
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    painter = QPainter(img)
    renderer.render(painter, QRectF(0, 0, size, size))
    _ = painter.end()
    return bytes(img.constBits())[: size * size * 4]


def write_xcursor(path: Path, images: list[Image]) -> None:
    """images: list of (nominal size, xhot, yhot, delay, pixels)."""
    header_len, toc_len, chunk_header = 16, 12, 36
    pos = header_len + toc_len * len(images)
    toc: list[bytes] = []
    chunks: list[bytes] = []
    for size, xhot, yhot, delay, pixels in images:
        toc.append(struct.pack("<III", XCURSOR_IMAGE, size, pos))
        chunks.append(struct.pack("<IIIIIIIII", chunk_header, XCURSOR_IMAGE, size, 1,
                                  size, size, xhot, yhot, delay) + pixels)
        pos += chunk_header + len(pixels)
    with open(path, "wb") as f:
        _ = f.write(XCURSOR_MAGIC + struct.pack("<III", header_len, 0x10000, len(images)))
        _ = f.write(b"".join(toc) + b"".join(chunks))


def build(src: Path, out: Path, breeze_cursors: Path, name: str, comment: str) -> dict[str, int]:
    """src: elementary's icons/cursors folder. Returns a stats dict."""
    _ = os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication
    # kept in a variable: the application must live while the cursors are rendered
    _app = QGuiApplication.instance() or QGuiApplication([])

    scalable, xcursors = out / "cursors_scalable", out / "cursors"
    _ = shutil.copytree(src / "cursors_scalable", scalable)
    xcursors.mkdir()
    stats = {"metadata frames fixed": 0, "Xcursor files": 0}

    shapes = sorted(p.name for p in scalable.iterdir() if p.is_dir())
    for shape in shapes:
        stats["metadata frames fixed"] += fix_metadata(scalable / shape)
        images: list[Image] = [(size, xhot, yhot, delay, render(scalable / shape / f"{stem}.svg", size))
                  for size, xhot, yhot, stem, delay in read_in(src / f"{shape}.in")]
        write_xcursor(xcursors / shape, images)
        stats["Xcursor files"] += 1

    # aliases: elementary's own table, then Breeze's names
    aliases = meson_aliases(src / "meson.build")
    for alias, target in aliases.items():
        for folder in (scalable, xcursors):
            if not (folder / alias).exists():
                (folder / alias).symlink_to(target)
    stats["elementary aliases"] = len(aliases)

    mapped = forwarded = 0
    if breeze_cursors.is_dir():
        bz_scalable = breeze_cursors / "cursors_scalable"
        for entry in sorted(bz_scalable.iterdir()):
            alias = entry.name
            if (scalable / alias).exists() or (scalable / alias).is_symlink():
                continue
            canonical = entry.resolve().name
            target = (aliases.get(alias) or (canonical if canonical in shapes else None)
                      or aliases.get(canonical) or BREEZE_TO_ELEMENTARY.get(canonical))
            if target:
                (scalable / alias).symlink_to(target)
                (xcursors / alias).symlink_to(target)
                mapped += 1
            else:  # nothing like it in elementary: use Breeze's own
                (scalable / alias).symlink_to(entry.resolve())
                bz_x = breeze_cursors / "cursors" / alias
                if bz_x.exists():
                    (xcursors / alias).symlink_to(bz_x.resolve())
                forwarded += 1
    else:
        print(f"  warning: {breeze_cursors} not found; Breeze-only cursor names skipped")
    stats["Breeze names mapped to elementary"] = mapped
    stats["Breeze names forwarded to Breeze"] = forwarded

    _ = shutil.copy2(src.parent / "COPYING", out / "COPYING")
    _ = shutil.copy2(Path(__file__).resolve().parent.parent / "CREDITS.md", out / "CREDITS.md")
    _ = (out / "index.theme").write_text(
        f"[Icon Theme]\nName={name}\nComment={comment}\nInherits=breeze_cursors\n",
        encoding="utf-8")
    return stats
