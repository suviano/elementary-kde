"""Icons Plasma needs that elementary does not draw, derived from elementary art.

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

from recolor import STYLESHEET

LEVELS = {"none": 0, "weak": 1, "ok": 2, "good": 3, "excellent": 3}
DIM = 0.3  # opacity of the parts that are "off"
BADGE = 'transform="translate(9 9) scale(0.4375)"'  # 16 px icon -> 7 px corner badge
BADGES = {
    "": None,
    "-locked": ("status/symbolic/changes-prevent-symbolic.svg", "ColorScheme-Text"),
    "-limited": ("emblems/symbolic/emblem-important-symbolic.svg", "ColorScheme-NeutralText"),
}


def _path_data(svg_file):
    paths = re.findall(r"""\sd\s*=\s*(['"])(.*?)\1""", svg_file.read_text(encoding="utf-8"), re.S)
    if len(paths) != 1:
        raise ValueError(f"{svg_file}: expected one path, found {len(paths)}")
    return " ".join(paths[0][1].split())


def wifi_levels(out):
    """Write the level icons into status/symbolic. Returns how many."""
    parts = re.split(r"(?<=Z)\s+(?=M)", _path_data(out / "devices/symbolic/network-wireless-symbolic.svg"))
    if len(parts) != 3:
        raise ValueError(f"network-wireless-symbolic: expected 3 shapes, found {len(parts)}")
    outer, middle, dot = parts
    badges = {k: v and (_path_data(out / v[0]), v[1]) for k, v in BADGES.items()}

    count = 0
    for level, lit in LEVELS.items():
        shapes = [(dot, lit >= 1), (middle, lit >= 2), (outer, lit >= 3)]
        body = "".join(
            f'\n  <path class="ColorScheme-Text" fill="currentColor"'
            f'{"" if on else f" opacity={chr(34)}{DIM}{chr(34)}"} d="{d}"/>'
            for d, on in shapes)
        for suffix, badge in badges.items():
            extra = "" if badge is None else (
                f'\n  <g {BADGE}><path class="{badge[1]}" fill="currentColor" d="{badge[0]}"/></g>')
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
                   f"\n  <defs>{STYLESHEET}</defs>{body}{extra}\n</svg>\n")
            target = out / "status/symbolic" / f"network-wireless-signal-{level}{suffix}-symbolic.svg"
            if not target.exists():
                target.write_text(svg, encoding="utf-8")
                count += 1
    return count
