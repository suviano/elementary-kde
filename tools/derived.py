"""Icons Plasma needs that elementary does not draw: Wi-Fi levels, flight mode
and Bluetooth tethering derived from elementary art, mobile-data bars drawn in
its style.

Wi-Fi signal levels: elementary ships one monochrome Wi-Fi icon
(network-wireless-symbolic: outer arc, middle arc, dot) and only full-color
signal-strength icons at 32/48 px. The panel needs monochrome levels, so each
level is made from the monochrome icon by dimming the parts that are "off",
plus lock / warning badges (from changes-prevent-symbolic and
emblem-important-symbolic) for secured and limited-connectivity networks.

Generated names follow GNOME's convention, network-wireless-signal-<level>-symbolic,
and Plasma's names are pointed at them in kde-aliases.txt.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from recolor import STYLESHEET

LEVELS = {"none": 0, "weak": 1, "ok": 2, "good": 3, "excellent": 3}
DIM = 0.3  # opacity of the parts that are "off"
BADGE = 'transform="translate(9 9) scale(0.4375)"'  # 16 px icon -> 7 px corner badge
BADGES: dict[str, tuple[str, str] | None] = {
    "": None,
    "-locked": ("status/symbolic/changes-prevent-symbolic.svg", "ColorScheme-Text"),
    "-limited": ("emblems/symbolic/emblem-important-symbolic.svg", "ColorScheme-NeutralText"),
}


def _path_data(svg_file: Path) -> str:
    paths: list[tuple[str, str]] = re.findall(r"""\sd\s*=\s*(['"])(.*?)\1""", svg_file.read_text(encoding="utf-8"), re.DOTALL)
    if len(paths) != 1:
        raise ValueError(f"{svg_file}: expected one path, found {len(paths)}")
    return " ".join(paths[0][1].split())


def wifi_levels(out: Path) -> int:
    """Write the level icons into status/symbolic. Returns how many."""
    parts = re.split(r"(?<=Z)\s+(?=M)", _path_data(out / "devices/symbolic/network-wireless-symbolic.svg"))
    if len(parts) != 3:
        raise ValueError(f"network-wireless-symbolic: expected 3 shapes, found {len(parts)}")
    outer, middle, dot = parts
    badges = {k: None if v is None else (_path_data(out / v[0]), v[1]) for k, v in BADGES.items()}

    count = 0
    for level, lit in LEVELS.items():
        shapes = [(dot, lit >= 1), (middle, lit >= 2), (outer, lit >= 3)]
        body = "".join(
            (f'\n  <path class="ColorScheme-Text" fill="currentColor"'
             f'{"" if on else f" opacity={chr(34)}{DIM}{chr(34)}"} d="{d}"/>')
            for d, on in shapes)
        for suffix, badge in badges.items():
            extra = "" if badge is None else (
                f'\n  <g {BADGE}><path class="{badge[1]}" fill="currentColor" d="{badge[0]}"/></g>')
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
                   f"\n  <defs>{STYLESHEET}</defs>{body}{extra}\n</svg>\n")
            target = out / "status/symbolic" / f"network-wireless-signal-{level}{suffix}-symbolic.svg"
            if not target.exists():
                _ = target.write_text(svg, encoding="utf-8")
                count += 1
    return count


def _write(out: Path, rel: str, body: str) -> int:
    target = out / rel
    if target.exists():
        return 0
    _ = target.write_text((f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
                           f"\n  <defs>{STYLESHEET}</defs>{body}\n</svg>\n"), encoding="utf-8")
    return 1


def flight_mode(out: Path) -> int:
    """Airplane silhouette from elementary's color airplane-mode icon: its outline
    path (path28061) without the inner contour, filled with the text color.
    Writes airplane-mode-symbolic (on) and airplane-mode-disabled-symbolic (off)."""
    root = ET.parse(out / "status/48/airplane-mode.svg").getroot()
    parents = {child: parent for parent in root.iter() for child in parent}
    path = next((e for e in root.iter() if e.get("id") == "path28061"), None)
    if path is None:
        raise ValueError("airplane-mode.svg: silhouette path28061 not found")
    d = path.get("d")
    if d is None:
        raise ValueError("airplane-mode.svg: path28061 has no path data")
    outer = re.split(r"(?<=[zZ])\s*(?=[mM])", d.strip())[0]
    transforms: list[str] = []
    node = path
    while node in parents:  # carry the ancestors' transforms
        node = parents[node]
        if transform := node.get("transform"):
            transforms.insert(0, transform)
    # 48 px artwork -> 16 px, then the artwork's own transforms
    groups = ['<g transform="scale(0.3333333)">'] + [f'<g transform="{t}">' for t in transforms]
    def plane(opacity: float | None) -> str:
        op = "" if opacity is None else f' opacity="{opacity}"'
        return ("\n  " + "".join(groups) + f'<path class="ColorScheme-Text" fill="currentColor"{op} d="{outer}"/>'
                + "</g>" * len(groups))
    return (_write(out, "status/symbolic/airplane-mode-symbolic.svg", plane(None))
            + _write(out, "status/symbolic/airplane-mode-disabled-symbolic.svg", plane(DIM)))


# Mobile data: elementary has no signal-bar art, so these are drawn here in its
# symbolic style (solid, rounded): four bars, lit by level, GNOME's names.
BARS = [(0.5, 11), (4.5, 8), (8.5, 5), (12.5, 2)]  # (x, top); 3 px wide, bottom at 15
LOCK_TOP_LEFT = 'transform="scale(0.4375)"'  # badge in the empty top-left corner


def mobile_levels(out: Path) -> int:
    lock = _path_data(out / "status/symbolic/changes-prevent-symbolic.svg")
    count = 0
    for level, lit in {"none": 0, "weak": 1, "ok": 2, "good": 3, "excellent": 4}.items():
        body = "".join(
            (f'\n  <rect class="ColorScheme-Text" fill="currentColor"'
             f'{"" if i < lit else f" opacity={chr(34)}{DIM}{chr(34)}"}'
             f' x="{x}" y="{top}" width="3" height="{15 - top}" rx="1"/>')
            for i, (x, top) in enumerate(BARS))
        badge = (f'\n  <g {LOCK_TOP_LEFT}><path class="ColorScheme-Text" fill="currentColor" d="{lock}"/></g>')
        count += _write(out, f"status/symbolic/network-cellular-signal-{level}-symbolic.svg", body)
        count += _write(out, f"status/symbolic/network-cellular-signal-{level}-locked-symbolic.svg", body + badge)
    return count


def bluetooth_tethering(out: Path) -> int:
    """Internet over Bluetooth: elementary's Wi-Fi icon (small, lower left) next to
    its Bluetooth rune (right), the same arrangement as Breeze's icon. Shape
    bounds in 16 px units: Wi-Fi x 0.5-15.5 y 3-14.2, rune x 4-12 y 1-15."""
    wifi = _path_data(out / "devices/symbolic/network-wireless-symbolic.svg")
    rune = _path_data(out / "devices/symbolic/bluetooth-symbolic.svg")
    body = (f'\n  <g transform="translate(0 6) scale(0.6)">'
            f'<path class="ColorScheme-Text" fill="currentColor" d="{wifi}"/></g>'
            f'\n  <g transform="translate(6.7 -0.25) scale(0.75)">'
            f'<path class="ColorScheme-Text" fill="currentColor" d="{rune}"/></g>')
    return _write(out, "status/symbolic/network-wireless-bluetooth-symbolic.svg", body)


# Panel/tray versions of elementary icons that are drawn edge to edge for
# toolbars: in a row of status icons they look bigger and heavier than their
# neighbours (clipboard: 14x16 px, 49% ink; Wi-Fi: 15x11, 22%). Each is the
# elementary icon unchanged, scaled down around its centre. Only the names the
# tray asks for are written, so toolbars keep the full-size originals.
TRAY_VARIANTS: list[tuple[str, str, float] | tuple[str, str, float, float]] = [
    # (new name, elementary source, scale[, opacity for "off" states])
    ("status/symbolic/klipper-symbolic", "actions/symbolic/edit-paste-symbolic", 0.8),
    ("status/symbolic/media-playback-playing", "actions/symbolic/media-playback-start-symbolic", 0.8),
    ("status/symbolic/media-playback-paused", "actions/symbolic/media-playback-pause-symbolic", 0.8),
    ("status/symbolic/media-playback-stopped", "actions/symbolic/media-playback-stop-symbolic", 0.8),
    ("status/symbolic/audio-volume-high", "status/symbolic/audio-volume-high-symbolic", 0.85),
    ("status/symbolic/audio-volume-medium", "status/symbolic/audio-volume-medium-symbolic", 0.85),
    ("status/symbolic/audio-volume-low", "status/symbolic/audio-volume-low-symbolic", 0.85),
    ("status/symbolic/audio-volume-muted", "status/symbolic/audio-volume-muted-symbolic", 0.85),
    # the rune is 14 px tall of 16 (Wi-Fi 11); "off" is the rune dimmed, like
    # Wi-Fi and flight mode off (elementary's bluetooth-disabled is a faint
    # 48 px line drawing)
    ("status/symbolic/network-bluetooth", "devices/symbolic/bluetooth-symbolic", 0.8),
    ("status/symbolic/network-bluetooth-inactive", "devices/symbolic/bluetooth-symbolic", 0.8, DIM),
]
_ROOT_RE = re.compile(r"<svg\b[^>]*>", re.DOTALL)


def tray_variants(out: Path) -> int:
    count = 0
    for name, source, scale, *opacity in TRAY_VARIANTS:
        target = out / f"{name}.svg"
        if target.exists():
            continue
        text = (out / f"{source}.svg").resolve().read_text(encoding="utf-8")
        root = _ROOT_RE.search(text)
        if root is None:
            raise ValueError(f"{source}.svg: no <svg> element")
        size = re.search(r"""\bwidth\s*=\s*['"]([\d.]+)""", root.group(0))
        c = float(size.group(1)) / 2 if size else 8
        end = text.rindex("</svg>")
        _ = target.write_text(
            (f'{text[:root.end()]}<g transform="translate({c} {c}) scale({scale}) translate({-c} {-c})"'
             f'{f" opacity={chr(34)}{opacity[0]}{chr(34)}" if opacity else ""}>'
             f"{text[root.end():end]}</g>{text[end:]}"), encoding="utf-8")
        count += 1
    return count


def brightness(out: Path) -> int:
    """Panel versions of elementary's display-brightness-symbolic. The original
    is a hollow ring with hairline rays (15x15 px, 14% ink), which reads as
    thin and faint beside the solid Wi-Fi, bell and battery icons. Here the
    ring's inner circle is dropped (solid disc), the rays get a 0.5 px outline
    in the same colour (1 -> 1.5 px), and the drawing, centred at (7.5, 8.5) in
    the original, is moved to the centre. brightness-low dims the rays."""
    d = _path_data(out / "status/symbolic/display-brightness-symbolic.svg")
    subpaths = re.split(r"(?<=[zZ])\s*(?=[mM])", d)
    radii = {i: float(m.group(1)) for i, s in enumerate(subpaths)
             if (m := re.search(r"A ([\d.]+) \1 0 0 [01] ", s)) and float(m.group(1)) > 1}
    if len(radii) != 2:
        raise ValueError(f"display-brightness-symbolic: expected a ring of 2 circles, found {len(radii)}")
    disc = subpaths[max(radii, key=lambda i: radii[i])]  # the smaller circle (the hole) is left out
    rays = " ".join(s for i, s in enumerate(subpaths) if i not in radii)

    def sun(ray_opacity: float | None) -> str:
        op = "" if ray_opacity is None else f' opacity="{ray_opacity}"'
        return ('\n  <g transform="translate(0.5 -0.5)">'
                f'<path class="ColorScheme-Text" fill="currentColor" d="{disc}"/>'
                f'<path class="ColorScheme-Text" fill="currentColor" stroke="currentColor" '
                f'stroke-width="0.5" stroke-linejoin="round"{op} d="{rays}"/></g>')
    return (_write(out, "status/symbolic/brightness-high.svg", sun(None))
            + _write(out, "status/symbolic/brightness-low.svg", sun(DIM)))
