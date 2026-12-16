"""Colorful panel and tray icons for Elementary-KDE (not the Mono variant).

Runs on the color theme after Elementary-KDE-Mono has been copied from it, so
Mono keeps the monochrome tray that aliases.py and derived.py built. Rules in
kde-tray-color.txt point Plasma's tray names (battery-070, network-wireless-60,
network-bluetooth, update-high...) at elementary's full-color art instead.

The replaced links stay where the monochrome ones were, in each context's
`symbolic` folder, which serves every size. Icons drawn from elementary's art
(faded, badged) are written to `<context>/tray/`, a folder index.theme does not
list: it holds no icon names of its own, only files the links point at.

Names elementary draws itself at a small size are never replaced, so GTK apps
and toolbars keep elementary's own icons.
"""
import fnmatch
import os
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Container
from pathlib import Path

import aliases
import derived

SVG = "{http://www.w3.org/2000/svg}"
SIZE_PREF = ["24", "32", "16", "48", "64", "128", "tray"]  # tray is 22 px; then icons drawn here
MODIFIERS = {"panel", "dim", "locked", "limited", "error", "connected", "dot", "off",
             "waves1", "waves2", "waves3", "loud", "louder", "mute"}
PANEL = 0.85  # like the monochrome panel icons (derived.py)
DIM = 0.35  # a little stronger than the monochrome 0.3: color art is lighter
BADGES = {"locked": "status/16/locked.svg", "limited": "status/16/dialog-warning.svg",
          "error": "status/16/dialog-error.svg", "connected": "emblems/16/emblem-default.svg"}
DOT_COLOR = "#ed5353"  # elementary strawberry 300
SLASH_COLOR = "#ad5f00"  # elementary banana 900: reads on light and dark panels
# sound waves beside a speaker (volume levels): blueberry 500; above 100 %
# volume orange 500 ("loud", Plasma's -high-warning) and strawberry 500
# ("louder", -high-danger); "mute" puts a strawberry cross where the waves go
WAVE_COLORS = {"": "#3689e6", "loud": "#f37329", "louder": "#c6262e", "mute": "#c6262e"}
WAVE_SPEAKER = 0.78  # the speaker's scale, moved left to make room for the waves
SKIP = {f"{SVG}metadata", "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}namedview"}


def _glob(out: Path, pattern: str) -> list[Path]:
    """`pattern` under each real context folder (not the @2x/@3x links to them)."""
    return sorted(f for ctx in out.iterdir() if ctx.is_dir() and not ctx.is_symlink() for f in ctx.glob(pattern))


def color_file(out: Path, name: str) -> Path | None:
    """elementary's own color art for `name`, best tray size first."""
    for size in SIZE_PREF:
        for f in _glob(out, f"{size}/{name}.svg"):
            if f.resolve().is_relative_to(out.resolve()):
                return f
    return None


def _size(root: ET.Element) -> float:
    return float(re.sub(r"[^\d.]", "", root.get("width", "16")) or 16)


def _wrap(root: ET.Element, **attrs: str) -> ET.Element:
    """Move the drawing into a group with `attrs`; returns the group."""
    group = ET.Element(f"{SVG}g", attrs)
    for child in [c for c in root if c.tag not in SKIP]:
        root.remove(child)
        group.append(child)
    root.append(group)
    return group


def _prefix_ids(root: ET.Element, prefix: str) -> None:
    """Rename every id (and its url(#id) / #id references) to avoid clashes."""
    ids = {i for e in root.iter() if (i := e.get("id"))}
    if not ids:
        return
    ref = re.compile(r"#(" + "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True)) + r")\b")
    for e in root.iter():
        for key, value in e.attrib.items():
            if key == "id" and value in ids:
                e.set(key, prefix + value)
            elif "#" in value:
                e.set(key, ref.sub(lambda m: "#" + prefix + m.group(1), value))


def _badge(out: Path, root: ET.Element, which: str) -> None:
    badge = ET.parse(out / BADGES[which]).getroot()
    _prefix_ids(badge, f"{which}-")
    size, bsize = _size(root), _size(badge)
    half = size / 2
    group = ET.SubElement(root, f"{SVG}g", {"transform": f"translate({half} {half}) scale({half / bsize})"})
    group.extend(c for c in badge if c.tag not in SKIP)


def _dot(root: ET.Element) -> None:
    """A red dot in the upper right, cut out of the drawing with a gap."""
    s = _size(root)
    cx, cy, r, gap = 0.78 * s, 0.22 * s, 0.16 * s, 0.07 * s
    group = _wrap(root, mask="url(#tray-dot-cut)")
    defs = ET.Element(f"{SVG}defs")
    root.insert(list(root).index(group), defs)
    mask = ET.SubElement(defs, f"{SVG}mask", {"id": "tray-dot-cut", "maskUnits": "userSpaceOnUse",
                                              "x": "0", "y": "0", "width": f"{s}", "height": f"{s}"})
    _ = ET.SubElement(mask, f"{SVG}rect", {"width": f"{s}", "height": f"{s}", "fill": "#fff"})
    _ = ET.SubElement(mask, f"{SVG}circle", {"cx": f"{cx}", "cy": f"{cy}", "r": f"{r + gap}", "fill": "#000"})
    _ = ET.SubElement(root, f"{SVG}circle", {"cx": f"{cx}", "cy": f"{cy}", "r": f"{r}", "fill": DOT_COLOR})


def _slash(root: ET.Element) -> None:
    """A diagonal slash from upper left to lower right, cut out of the drawing
    with a gap (like elementary's crossed-out symbolic icons)."""
    s = _size(root)
    a, b, w, gap = 0.12 * s, 0.88 * s, 0.11 * s, 0.07 * s
    line = {"x1": f"{a}", "y1": f"{a}", "x2": f"{b}", "y2": f"{b}", "stroke-linecap": "round"}
    group = _wrap(root, mask="url(#tray-slash-cut)")
    defs = ET.Element(f"{SVG}defs")
    root.insert(list(root).index(group), defs)
    mask = ET.SubElement(defs, f"{SVG}mask", {"id": "tray-slash-cut", "maskUnits": "userSpaceOnUse",
                                              "x": "0", "y": "0", "width": f"{s}", "height": f"{s}"})
    _ = ET.SubElement(mask, f"{SVG}rect", {"width": f"{s}", "height": f"{s}", "fill": "#fff"})
    _ = ET.SubElement(mask, f"{SVG}line", line | {"stroke": "#000", "stroke-width": f"{w + 2 * gap}"})
    _ = ET.SubElement(root, f"{SVG}line", line | {"stroke": SLASH_COLOR, "stroke-width": f"{w}"})


def _waves(root: ET.Element, count: int, color: str) -> None:
    """Shrink the speaker into the left part and draw `count` of three arcs
    to its right, or with count 0 a cross (muted)."""
    s = _size(root)
    _ = _wrap(root, transform=f"translate({-0.13 * s} {s / 2}) scale({WAVE_SPEAKER}) translate(0 {-s / 2})")
    cx, cy, w = 0.45 * s, 0.5 * s, 0.075 * s
    paths: list[str] = []
    for r in (0.17 * s, 0.31 * s, 0.45 * s)[:count]:
        dx, dy = 0.64 * r, 0.77 * r  # the arc spans about 100 degrees
        paths.append(f"M {cx + dx:.3f} {cy - dy:.3f} A {r:.3f} {r:.3f} 0 0 1 {cx + dx:.3f} {cy + dy:.3f}")
    if count == 0:
        x, h = 0.77 * s, 0.13 * s
        paths.append(f"M {x - h:.3f} {cy - h:.3f} L {x + h:.3f} {cy + h:.3f}")
        paths.append(f"M {x - h:.3f} {cy + h:.3f} L {x + h:.3f} {cy - h:.3f}")
    for d in paths:
        _ = ET.SubElement(root, f"{SVG}path", {"d": d, "fill": "none", "stroke": color,
                                               "stroke-width": f"{w:.3f}", "stroke-linecap": "round"})


def drawn(out: Path, source: Path, mods: list[str], prefixes: dict[str, str]) -> Path:
    """Write `source` with `mods` applied into <context>/tray/; returns the file."""
    ctx = source.relative_to(out).parts[0]
    target = out / ctx / "tray" / f"{source.stem}-{'-'.join(mods)}.svg"
    if target.exists():
        return target
    ET.register_namespace("", SVG[1:-1])
    for prefix, uri in prefixes.items():
        ET.register_namespace(prefix, uri)
    tree = ET.parse(source.resolve())
    root = tree.getroot()
    if "panel" in mods:
        c = _size(root) / 2
        _ = _wrap(root, transform=f"translate({c} {c}) scale({PANEL}) translate({-c} {-c})")
    if waves := [m for m in mods if m.startswith("waves") or m == "mute"]:
        color = WAVE_COLORS[next((m for m in ("mute", "louder", "loud") if m in mods), "")]
        _waves(root, 0 if waves[0] == "mute" else int(waves[0][5:]), color)
    if "dim" in mods:
        _ = _wrap(root, opacity=f"{DIM}")
    for which in BADGES:
        if which in mods:
            _badge(out, root, which)
    if "dot" in mods:
        _dot(root)
    if "off" in mods:
        _slash(root)
    target.parent.mkdir(exist_ok=True)
    tree.write(target, encoding="utf-8", xml_declaration=True, method="xml")
    return target


# elementary's palette: banana 100 (disc), 300 (rays), 500 (disc outline)
SUN = {"disc": "#fff394", "rays": "#ffe16b", "edge": "#f9c440"}
# the sun on the monitor's screen: scale of the 16 px sun, and the centre of
# the glass in elementary's 24 px video-display
SUN_ON_SCREEN = (0.68, 12.0, 9.5)
# video-display's dark glass gradient (top, bottom), and the lit screens that
# replace it: blueberry 300 -> 700, and for low brightness 500 -> 900
GLASS = ("#352f39", "#261e2b")
SCREENS = {"brightness-high": (("#64baff", "#0d52bf"), 1.0),
           "brightness-low": (("#3689e6", "#002e99"), 0.4)}
GLARE = "rect3872-1-8"  # the glare across the glass; the sun goes under it


def _lit(source: Path, screen: tuple[str, str]) -> ET.Element:
    """`source` with its dark glass gradient replaced by a lit screen."""
    art = source.read_text(encoding="utf-8")
    if not all(color in art for color in GLASS):
        raise ValueError(f"{source}: the screen's gradient colors changed upstream")
    for dark, color in zip(GLASS, screen, strict=True):
        art = art.replace(dark, color)
    return ET.fromstring(art.encode("utf-8"))


def lit_phone(out: Path, prefixes: dict[str, str]) -> None:
    """devices/tray/phone-lit: elementary's color phone with its screen lit
    blue like the brightness icons. With its original near-black glass it
    vanished on a dark panel."""
    source = color_file(out, "phone")
    if source is None:
        print("  warning: phone not found; skipping the tray phone")
        return
    ET.register_namespace("", SVG[1:-1])
    for prefix, uri in prefixes.items():
        ET.register_namespace(prefix, uri)
    root = _lit(source, SCREENS["brightness-high"][0])
    target = out / "devices/tray/phone-lit.svg"
    target.parent.mkdir(exist_ok=True)
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True, method="xml")


def suns(out: Path, prefixes: dict[str, str]) -> int:
    """status/tray/brightness-high and -low: elementary's color monitor with a
    lit blue screen (darker for low) and derived.py's solid panel sun on it. The
    original near-black monitor vanished on a dark panel, and a sun on its own
    read as a weather icon."""
    display = color_file(out, "video-display")
    if display is None:
        print("  warning: video-display not found; skipping tray brightness icons")
        return 0
    disc, rays = derived.sun_shapes(out)
    ET.register_namespace("", SVG[1:-1])
    for prefix, uri in prefixes.items():
        ET.register_namespace(prefix, uri)
    k, cx, cy = SUN_ON_SCREEN
    count = 0
    for name, (screen, ray_opacity) in SCREENS.items():
        target = out / "status/tray" / f"{name}.svg"
        if target.exists():
            continue
        root = _lit(display, screen)
        glare = next((i for i, e in enumerate(root) if e.get("id") == GLARE), len(root))
        # the sun is centred at (7.5, 8.5) in its own drawing
        root.insert(glare, ET.fromstring(
            f'<g xmlns="http://www.w3.org/2000/svg" transform="translate({cx - 7.5 * k:g} {cy - 8.5 * k:g}) scale({k})">'
            f'<path fill="{SUN['rays']}" stroke="{SUN['rays']}" stroke-width="0.9" stroke-linejoin="round" opacity="{ray_opacity}" d="{rays}"/>'
            f'<path fill="{SUN['disc']}" stroke="{SUN['edge']}" stroke-width="0.5" d="{disc}"/></g>'))
        target.parent.mkdir(exist_ok=True)
        ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True, method="xml")
        count += 1
    return count


def apply(out: Path, rules: list[aliases.Rule], breeze: Path, own_small: Container[str],
          prefixes: dict[str, str]) -> dict[str, int]:
    if not breeze.is_dir():
        print(f"  warning: {breeze} not found; skipping colorful tray icons")
        return {}
    _ = suns(out, prefixes)
    lit_phone(out, prefixes)
    bz = aliases.index_breeze(breeze)
    # Breeze names, literal rule names, and the tray names derived.py wrote here
    # a leading "!" replaces the name even where elementary draws it itself
    forced = {p[1:] for p, _ in rules if p.startswith("!")}
    rules = [(p.removeprefix("!"), t) for p, t in rules]
    names = sorted(set(bz) | {p for p, _ in rules if not any(c in p for c in "*?[")}
                   | {f.stem for f in _glob(out, "symbolic/*.svg")})
    stats: defaultdict[str, int] = defaultdict(int)
    missing: set[str] = set()
    kept: list[str] = []
    for name in names:
        rule = next((t for p, t in rules if fnmatch.fnmatchcase(name, p)), None)
        if rule is None:
            continue
        if name in own_small and name not in forced:
            stats["kept elementary's own"] += 1
            kept.append(name)
            continue
        base, _, mod = rule.partition(":")
        mods = [m for m in mod.split("+") if m]
        if unknown := set(mods) - MODIFIERS:
            raise ValueError(f"kde-tray-color.txt: unknown modifier {unknown} in {rule!r}")
        source = color_file(out, base)
        if source is None:
            missing.add(base)
            continue
        target = drawn(out, source, mods, prefixes) if mods else source
        current = _glob(out, f"symbolic/{name}.svg")
        if not current and name in bz:
            current = [out / aliases.CONTEXT_MAP[bz[name][0]] / "symbolic" / f"{name}.svg"]
        for path in current:
            if path.exists() or path.is_symlink():
                path.unlink()
            path.symlink_to(os.path.relpath(target, path.parent))
            stats["linked to color art"] += 1
    stats["drawn from color art"] = len(_glob(out, "tray/*.svg"))
    if kept:
        print("  kept elementary's own: " + " ".join(kept))
    for t in sorted(missing):
        print(f"  warning: color tray target {t!r} does not exist in the theme")
    return dict(stats)
