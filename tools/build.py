#!/usr/bin/env python3
"""Build the Elementary-KDE icon themes from elementary's source tree.

    python3 -I tools/build.py [--src icons] [--out-dir .] [--install]

Three themes are produced side by side:
  Elementary-KDE       elementary's full-color action icons in toolbars/menus
  Elementary-KDE-Mono  action icons replaced by elementary's monochrome
                       (-symbolic) versions where one exists, so toolbars and
                       menus follow the color scheme like Breeze does
  Elementary-KDE-Cursors  elementary's cursors (tools/cursors.py)

Steps (replacing elementary's meson build, which targets GTK):
  1. copy the context folders (actions, apps, ...) keeping relative symlinks
  2. composite mimetype glyphs onto their base documents (mimes/meson.build)
  3. create the symlinks listed in the per-folder meson.build files
  4. recolor symbolic icons for KDE (tools/recolor.py)
  4b. alias Plasma's panel/tray icon names (tools/aliases.py, kde-aliases.txt)
  5. write a KDE-flavoured index.theme and the @2x/@3x scale symlinks
  6. copy to the Mono variant and swap its action icons (monochrome_actions)
  7. colorful tray icons in Elementary-KDE only (tools/colortray.py,
     kde-tray-color.txt); Mono keeps the monochrome tray
  8. in Elementary-KDE, swap the few action icons drawn as dark grey glyphs
     (invisible on dark themes) for their -symbolic twins (dark_glyph_actions)
"""
import argparse
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol, cast

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aliases
import colortray
import cursors
import derived
import recolor

THEME_NAME = "Elementary-KDE"
MONO_NAME = "Elementary-KDE-Mono"
CURSOR_NAME = "Elementary-KDE-Cursors"
CURSOR_COMMENT = "elementary cursors for KDE Plasma (based on elementary icons, GPL-3.0+)"
CREDITS = Path(__file__).resolve().parent.parent / "CREDITS.md"
COMMENT = "elementary icons adapted for KDE Plasma (based on elementary icons, GPL-3.0+)"
MONO_COMMENT = ("elementary icons adapted for KDE Plasma, with monochrome toolbar and menu "
                "icons (based on elementary icons, GPL-3.0+)")
MARKER = ".elementary-kde-build"  # guards rmtree to directories we created

CONTEXTS = [
    ("actions", "Actions"),
    ("apps", "Applications"),
    ("categories", "Categories"),
    ("devices", "Devices"),
    ("emblems", "Emblems"),
    ("mimes", "MimeTypes"),
    ("places", "Places"),
    ("status", "Status"),
]
SIZES = [16, 24, 32, 48, 64, 128]
SCALES = [1, 2, 3]
MAX_SIZE = 512
MIN_SIZE = 8

SVG_NS = "http://www.w3.org/2000/svg"
XML_PREFIXES = {
    "xlink": "http://www.w3.org/1999/xlink",
    "sodipodi": "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd",
    "inkscape": "http://www.inkscape.org/namespaces/inkscape",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "cc": "http://creativecommons.org/ns#",
    "dc": "http://purl.org/dc/elements/1.1/",
}


# ---------------------------------------------------------------- meson lists

def meson_lists(path: Path, name: str) -> Iterator[list[tuple[str, ...]]]:
    """Yield the entries (tuples of strings) of every `name = [ ... ]` block."""
    text = Path(path).read_text(encoding="utf-8")
    for block in re.finditer(rf"^{re.escape(name)}\s*=\s*\[(.*?)^\]", text, re.DOTALL | re.MULTILINE):
        entries: list[tuple[str, ...]] = []
        for line in block.group(1).splitlines():
            line = line.split("#", 1)[0]
            m = re.search(r"\[(.*)\]", line)
            if m:
                values: list[str] = re.findall(r"'([^']+)'", m.group(1))
                entries.append(tuple(values))
        yield entries


def link(dest_dir: Path, link_name: str, target: str) -> bool:
    """Create dest_dir/link_name -> target (relative), replacing nothing."""
    path = dest_dir / link_name
    if path.exists() or path.is_symlink():
        return False
    if not (dest_dir / target).exists():
        print(f"  warning: {path} -> missing {target}")
        return False
    path.symlink_to(target)
    return True


def apply_links(src: Path, out: Path) -> int:
    count = 0
    # apps: plain names, sizes without symbolic
    for entries in meson_lists(src / "apps/meson.build", "links"):
        for origin, dest in entries:
            for size in SIZES:
                d = out / "apps" / str(size)
                if d.is_dir():
                    count += link(d, f"{dest}.svg", f"{origin}.svg")

    # categories and places: same folder, symbolic gets the -symbolic suffix
    for ctx in ("categories", "places"):
        for entries in meson_lists(src / ctx / "meson.build", "links"):
            for entry in entries:
                if len(entry) == 2:
                    other, (origin, dest) = ctx, entry
                else:  # places: [directory, origin, link] across contexts
                    other, origin, dest = entry
                for size in [str(s) for s in SIZES] + ["symbolic"]:
                    sfx = "-symbolic" if size == "symbolic" else ""
                    d = out / ctx / size
                    target = f"{origin}{sfx}.svg" if other == ctx else f"../../{other}/{size}/{origin}{sfx}.svg"
                    if (d / target).exists():
                        d.mkdir(parents=True, exist_ok=True)
                        count += link(d, f"{dest}{sfx}.svg", target)

    # mimes
    for entries in meson_lists(src / "mimes/meson.build", "mime_links"):
        for origin, dest in entries:
            for size in SIZES:
                d = out / "mimes" / str(size)
                if (d / f"{origin}.svg").exists():
                    count += link(d, f"{dest}.svg", f"{origin}.svg")
    return count


# ------------------------------------------------------------ mime compositing

def composite(top_path: Path, base_path: Path, target: Path) -> None:
    """Port of scripts/composite-svg.py: put the glyph's shapes over the base."""
    # Keep the usual prefixes: QtSvg (unlike librsvg) matches attributes by
    # qualified name, so an "ns3:href" instead of "xlink:href" breaks gradients.
    ET.register_namespace("", SVG_NS)
    for prefix, uri in XML_PREFIXES.items():
        ET.register_namespace(prefix, uri)
    ns = f"{{{SVG_NS}}}"
    top = ET.parse(top_path).getroot()
    base_tree = ET.parse(base_path)
    base = base_tree.getroot()

    top_defs = top.find(f"{ns}defs")
    if top_defs is not None:
        base_defs = base.find(f"{ns}defs")
        if base_defs is None:
            base_defs = ET.Element(f"{ns}defs")
            base.insert(0, base_defs)
        base_defs.extend(list(top_defs))
    base.extend(el for el in top.findall(f"{ns}*") if el.tag not in (f"{ns}metadata", f"{ns}defs"))
    base_tree.write(target, encoding="utf-8", xml_declaration=True, method="xml")


def composite_mimes(src: Path, out: Path) -> int:
    count = 0
    for entries in meson_lists(src / "mimes/meson.build", "mime_types"):
        for icon, base in entries:
            for size in SIZES:
                top = src / "mimes" / str(size) / f"{icon}.svg"
                base_file = src / "mimes" / str(size) / f"{base}.svg"
                if top.is_file() and base_file.is_file():
                    target = out / "mimes" / str(size) / f"{icon}.svg"
                    target.unlink()  # the copied glyph-only file
                    composite(top, base_file, target)
                    count += 1
    return count


# ----------------------------------------------------------------- index.theme

def size_ranges(sizes: list[int]) -> dict[int, tuple[int, int]]:
    """Non-overlapping MinSize/MaxSize per size directory.

    elementary gives every directory MinSize=8, which is fine for GTK's 16/24
    requests but makes KDE's frequent 22px request pick 16px art. Each size
    here covers requests up to the midpoint to the next available size."""
    ranges: dict[int, tuple[int, int]] = {}
    for i, size in enumerate(sizes):
        lo = MIN_SIZE if i == 0 else ranges[sizes[i - 1]][1] + 1
        hi = MAX_SIZE if i == len(sizes) - 1 else (size + sizes[i + 1]) // 2 - 1
        ranges[size] = (lo, hi)
    return ranges


def write_index(out: Path) -> int:
    dirs: list[str] = []
    details: list[str] = []
    for ctx, context in CONTEXTS:
        sizes = [s for s in SIZES if (out / ctx / str(s)).is_dir()]
        ranges = size_ranges(sizes)
        entries = [(str(s), s, *ranges[s]) for s in sizes]
        if (out / ctx / "symbolic").is_dir():
            entries.append(("symbolic", 16, MIN_SIZE, MAX_SIZE))
        for scale in SCALES:
            prefix = ctx if scale == 1 else f"{ctx}@{scale}x"
            for sub, size, lo, hi in entries:
                name = f"{prefix}/{sub}"
                dirs.append(name)
                details.append(
                    f"[{name}]\nSize={size}\n"
                    + (f"Scale={scale}\n" if scale > 1 else "")
                    + f"Context={context}\nMinSize={lo}\nMaxSize={hi}\nType=Scalable\n"
                )
            if scale > 1:
                (out / prefix).symlink_to(ctx)

    header = f"""[Icon Theme]
Name={THEME_NAME}
Comment={COMMENT}
Inherits=breeze,hicolor
Example=folder
FollowsColorScheme=true

DesktopDefault=48
DesktopSizes=16,22,32,48,64,128
ToolbarDefault=22
ToolbarSizes=16,22,32,48
MainToolbarDefault=22
MainToolbarSizes=16,22,32,48
SmallDefault=16
SmallSizes=16,22,32,48
PanelDefault=48
PanelSizes=16,22,32,48,64,128
DialogDefault=32
DialogSizes=16,22,32,48,64,128

KDE-Extensions=.svg

Directories={",".join(dirs)}
"""
    _ = (out / "index.theme").write_text(header + "\n" + "\n".join(details), encoding="utf-8")
    return len(dirs)


# ----------------------------------------------------------------------- main

def fresh_dir(path: Path) -> None:
    if path.exists():
        if not (path / MARKER).exists():
            sys.exit(f"refusing to delete {path}: it was not created by this script")
        shutil.rmtree(path)
    path.mkdir(parents=True)
    (path / MARKER).touch()


def build(src: Path, out: Path, breeze: Path) -> set[str]:
    """Build the color theme; returns the names elementary draws at a small size."""
    fresh_dir(out)
    for ctx, _ in CONTEXTS:
        _ = shutil.copytree(src / ctx, out / ctx, symlinks=True,
                            ignore=shutil.ignore_patterns("meson.build"))
    _ = shutil.copy2(src / "COPYING", out / "COPYING")
    _ = shutil.copy2(CREDITS, out / "CREDITS.md")
    print(f"copied {len(CONTEXTS)} contexts")
    print(f"composited {composite_mimes(src, out)} mimetype icons")
    print(f"created {apply_links(src, out)} links from meson lists")
    own_small = {f.stem for f in out.glob("*/*/*.svg") if f.parent.name in ("16", "24", "symbolic")}

    svgs = [p for p in out.rglob("*.svg") if not p.is_symlink()]
    recolored = sum(recolor.convert_file(str(p)) for p in svgs)
    print(f"recolored {recolored} of {len(svgs)} svg files for KDE color schemes")
    print(f"generated {derived.wifi_levels(out)} Wi-Fi signal icons from elementary's Wi-Fi icon")
    generated = (f"generated {derived.mobile_levels(out)} mobile-data, "
                 f"{derived.flight_mode(out)} flight-mode and "
                 f"{derived.bluetooth_tethering(out)} Bluetooth tethering/connected icons")
    print(generated)
    print(f"generated {derived.tray_variants(out)} smaller tray versions of elementary icons")
    print(f"generated {derived.brightness(out)} tray brightness icons")
    print(f"generated {derived.updates(out)} tray software-update icons")
    print(f"generated {derived.notifications(out)} tray notification icons")
    folders = (derived.folder_glyphs(out), derived.folder_badges(out))
    print(f"generated {folders[0]} engraved folders and {folders[1]} badged symbolic folders")
    print(f"scaled {derived.devices(out)} device icons for the panel")
    print(f"generated {derived.disk_quota(out)} tray disk-quota icons")
    print(f"generated {derived.half_star(out)} half rating star")
    print(f"generated {derived.list_remove(out)} symbolic minus")
    print(f"generated {derived.chevrons(out)} chevrons")
    print(f"generated {derived.app_grid(out)} launcher app grid")
    print(f"generated {derived.folder_colors(out)} colored folders")

    rules = aliases.read_rules(Path(__file__).resolve().parent / "kde-aliases.txt")
    stats, report = aliases.apply(out, [c for c, _ in CONTEXTS], rules, breeze)
    print("Plasma name aliases: " + ", ".join(f"{v} {k}" for k, v in stats.items()))
    write_report(out.parent / "reports" / "fallbacks.txt", report)
    print(f"wrote index.theme with {write_index(out)} directories")
    return own_small


def write_report(path: Path, report: aliases.Report) -> None:
    """List what the fallback policy decided, for review in kde-aliases.txt."""
    path.parent.mkdir(exist_ok=True)
    lines = [
        "# Generated by tools/build.py. Breeze names this theme lacks, and what KDE",
        "# would show instead (name<TAB>elementary icon). Override any line with a",
        "# rule in tools/kde-aliases.txt (an elementary target, @breeze or @keep).",
        "",
        f"## kept: close elementary variant shown ({len(report['kept'])})",
        *report["kept"],
        "",
        f"## forwarded to Breeze: the elementary fallback would mislead ({len(report['forwarded'])})",
        *report["forwarded"],
        "",
        f"## file types: elementary's icon for the type's family ({len(report['file_types'])})",
        "# (alias name, then generic icon, parent type, <media>-x-generic; see aliases.py)",
        *report["file_types"],
    ]
    _ = path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"fallback report: {path}")


def monochrome_actions(out: Path, only: set[str] | None = None) -> int:
    """Point each fixed-size action icon that has an elementary -symbolic twin
    at that twin (only the names in `only`, if given). Only the actions context
    changes; folders, devices, mimetypes and apps keep their color art."""
    symbolic: dict[str, Path] = {}  # name-symbolic -> path, preferring the symbolic folders
    for p in sorted(out.glob("*/symbolic/*-symbolic.svg")) + sorted(out.glob("*/[0-9]*/*-symbolic.svg")):
        # only elementary's own art: skip the links forwarded to Breeze
        if out.resolve() in p.resolve().parents:
            _ = symbolic.setdefault(p.stem, p)
    swapped = 0
    for size_dir in sorted(d for d in (out / "actions").iterdir() if d.name.isdigit()):
        for icon in sorted(size_dir.glob("*.svg")):
            twin = symbolic.get(f"{icon.stem}-symbolic")
            if icon.stem.endswith("-symbolic") or twin is None or (only is not None and icon.stem not in only):
                continue
            icon.unlink()
            icon.symlink_to(os.path.relpath(twin, size_dir))
            swapped += 1
    return swapped


DARK_GLYPH = 0.6  # share of an icon's ink that is dark grey, above which it vanishes on dark themes


def dark_glyph_actions(out: Path) -> set[str]:
    """Color action icons drawn as dark grey glyphs for light GTK themes (the
    window-close cross, text formatting, justify lines): rendered at 16 and 24
    px, the share of their ink that is dark (luminance < 0.4) and unsaturated.
    elementary's other action icons have light highlights or colour and read
    on dark backgrounds too."""
    _ = os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QRectF, QtMsgType, qInstallMessageHandler
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    _app = QGuiApplication.instance() or QGuiApplication([])
    _ = qInstallMessageHandler(lambda kind, _ctx, msg: None if kind != QtMsgType.QtFatalMsg else print(msg))
    twins = {p.stem for p in out.glob("*/symbolic/*-symbolic.svg")}
    dark: set[str] = set()
    for size in (16, 24):
        for icon in sorted((out / "actions" / str(size)).glob("*.svg")):
            if icon.stem.endswith("-symbolic") or f"{icon.stem}-symbolic" not in twins:
                continue
            img = QImage(size, size, QImage.Format.Format_ARGB32)
            img.fill(0)
            painter = QPainter(img)
            QSvgRenderer(str(icon)).render(painter, QRectF(0, 0, size, size))
            _ = painter.end()
            ink = grey = 0.0
            for y in range(size):
                for x in range(size):
                    c = img.pixelColor(x, y)
                    a = c.alphaF()
                    lum = 0.2126 * c.redF() + 0.7152 * c.greenF() + 0.0722 * c.blueF()
                    ink += a
                    grey += a * (lum < 0.4 and c.hsvSaturationF() < 0.25)
            if ink and grey / ink >= DARK_GLYPH:
                dark.add(icon.stem)
    _ = qInstallMessageHandler(None)
    return dark


def build_mono(color_out: Path, mono_out: Path) -> None:
    fresh_dir(mono_out)
    _ = shutil.copytree(color_out, mono_out, symlinks=True, dirs_exist_ok=True)
    print(f"{MONO_NAME}: swapped {monochrome_actions(mono_out)} action icons for monochrome")
    index = mono_out / "index.theme"
    text = index.read_text(encoding="utf-8")
    text = text.replace(f"Name={THEME_NAME}\n", f"Name={MONO_NAME}\n", 1)
    text = text.replace(f"Comment={COMMENT}\n", f"Comment={MONO_COMMENT}\n", 1)
    _ = index.write_text(text, encoding="utf-8")


ICON_DIR = Path.home() / ".local/share/icons"
# Plasma 6.8's cursor settings (kcm_cursortheme, plasma-apply-cursortheme) do
# not list cursor themes in ~/.local/share/icons unless XCURSOR_PATH is set,
# so cursors go to ~/.icons, the folder its "Get New Cursors" also uses.
CURSOR_DIR = Path.home() / ".icons"


def install(out: Path, name: str, base: Path = ICON_DIR) -> None:
    dest = base / name
    fresh_dir(dest)
    shutil.rmtree(dest)
    _ = shutil.copytree(out, dest, symlinks=True)
    print(f"installed to {dest}")


class Args(Protocol):
    """The parsed command line (see main)."""
    src: Path
    out_dir: Path
    breeze: Path
    breeze_cursors: Path
    install: bool


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    _ = ap.add_argument("--src", type=Path, default=root / "icons")
    _ = ap.add_argument("--out-dir", type=Path, default=root,
                        help="where the theme folders are written")
    _ = ap.add_argument("--breeze", type=Path, default=Path("/usr/share/icons/breeze"),
                        help="installed Breeze theme, used for Plasma's icon names")
    _ = ap.add_argument("--breeze-cursors", type=Path, default=Path("/usr/share/icons/breeze_cursors"),
                        help="installed Breeze cursors, used for cursor names elementary lacks")
    _ = ap.add_argument("--install", action="store_true",
                        help="copy the icon themes to ~/.local/share/icons/ and the cursors to ~/.icons/")
    args = cast(Args, cast(object, ap.parse_args()))  # argparse sets exactly these attributes
    color_out = (args.out_dir / THEME_NAME).resolve()
    mono_out = (args.out_dir / MONO_NAME).resolve()
    print(f"== {THEME_NAME}")
    own_small = build(args.src.resolve(), color_out, args.breeze)
    print(f"== {MONO_NAME}")
    build_mono(color_out, mono_out)
    print(f"== {THEME_NAME}: colorful tray")
    rules = aliases.read_rules(Path(__file__).resolve().parent / "kde-tray-color.txt")
    stats = colortray.apply(color_out, rules, args.breeze, own_small, XML_PREFIXES)
    print("tray: " + ", ".join(f"{v} {k}" for k, v in stats.items()))
    dark = dark_glyph_actions(color_out)
    print(f"swapped {monochrome_actions(color_out, dark)} dark-glyph action icons for monochrome: {' '.join(sorted(dark))}")
    print(f"== {CURSOR_NAME}")
    cursor_out = (args.out_dir / CURSOR_NAME).resolve()
    fresh_dir(cursor_out)
    stats = cursors.build(args.src.resolve() / "cursors", cursor_out, args.breeze_cursors,
                          CURSOR_NAME, CURSOR_COMMENT)
    print(", ".join(f"{v} {k}" for k, v in stats.items()))
    if args.install:
        install(color_out, THEME_NAME)
        install(mono_out, MONO_NAME)
        install(cursor_out, CURSOR_NAME, CURSOR_DIR)
        stale = ICON_DIR / CURSOR_NAME  # where earlier builds put the cursors
        if (stale / MARKER).exists():
            shutil.rmtree(stale)
            print(f"removed the old copy in {stale}")
        cache = Path.home() / ".cache/icon-cache.kcache"
        if cache.exists():
            cache.unlink()
        print("KDE icon cache cleared")


if __name__ == "__main__":
    main()
