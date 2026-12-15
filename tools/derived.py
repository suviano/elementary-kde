"""Icons Plasma needs that elementary does not draw: Wi-Fi levels, flight mode
and Bluetooth tethering derived from elementary art, mobile-data bars drawn in
its style, and folder colors recolored from elementary's folder.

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
    tethering = _write(out, "status/symbolic/network-wireless-bluetooth-symbolic.svg", body)
    return tethering + bluetooth_connected(out)


def bluetooth_connected(out: Path) -> int:
    """A device connected (network-bluetooth-activated): the panel rune (0.8,
    as network-bluetooth in TRAY_VARIANTS) between two dots, Breeze's sign for
    a live link. Rune bounds at 0.8: x 4.6-11.1, so the dots sit at 2 and 14."""
    rune = _path_data(out / "devices/symbolic/bluetooth-symbolic.svg")
    body = (f'\n  <g transform="translate(8 8) scale(0.8) translate(-8 -8)">'
            f'<path class="ColorScheme-Text" fill="currentColor" d="{rune}"/></g>'
            f'\n  <circle class="ColorScheme-Text" fill="currentColor" cx="2" cy="8" r="1"/>'
            f'\n  <circle class="ColorScheme-Text" fill="currentColor" cx="14" cy="8" r="1"/>')
    return _write(out, "status/symbolic/network-bluetooth-activated.svg", body)


# Panel/tray versions of elementary icons that are drawn edge to edge for
# toolbars: in a row of status icons they look bigger and heavier than their
# neighbours (clipboard: 14x16 px, 49% ink; Wi-Fi: 15x11, 22%). Each is the
# elementary icon unchanged, scaled down around its centre. Only the names the
# tray asks for are written, so toolbars keep the full-size originals.
MOON_SCALE = 1.15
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
    # privacy indicators: plasma-pa's microphone item (recording / muted; the
    # muted name is shared with the mute OSD, like audio-volume-* above) and
    # the camera indicator. Both glyphs are 16 px tall, edge to edge.
    ("status/symbolic/mic-on", "devices/symbolic/audio-input-microphone-symbolic", 0.85),
    # the OSD's level names, same size as muted (elementary has no levels);
    # separate from mic-on, which Elementary-KDE relinks to the color mic
    ("status/symbolic/microphone-sensitivity-high", "devices/symbolic/audio-input-microphone-symbolic", 0.85),
    ("status/symbolic/microphone-sensitivity-muted", "status/symbolic/microphone-sensitivity-muted-symbolic", 0.85),
    ("status/symbolic/camera-on", "devices/symbolic/camera-web-symbolic", 0.85),
    # sleep allowed ("inhibited" is in DISABLED_VARIANTS below); the moon is
    # drawn small (11x9 px, a weather icon with stars), so it is scaled up
    ("status/symbolic/system-suspend-uninhibited", "status/symbolic/weather-clear-night-symbolic", MOON_SCALE),
    # Lock Keys Status: elementary's caps/num lock keys are filled 16 px boxes
    ("status/symbolic/input-caps-on", "status/symbolic/caps-lock-symbolic", 0.85),
    ("status/symbolic/input-num-on", "status/symbolic/num-lock-symbolic", 0.85),
    ("status/symbolic/input-combo-on", "status/symbolic/caps-lock-symbolic", 0.85),
]
_ROOT_RE = re.compile(r"<svg\b[^>]*>", re.DOTALL)


def _scaled(text: str, source: str, scale: float, opacity: float | None = None) -> str:
    """The whole SVG drawing wrapped in a group scaled around its centre."""
    root = _ROOT_RE.search(text)
    if root is None:
        raise ValueError(f"{source}: no <svg> element")
    # centre in user units: the viewBox's when there is one (printer-symbolic
    # draws in 0..4.23), else the width's
    box = re.search(r"""\bviewBox\s*=\s*['"]([^'"]+)""", root.group(0))
    size = re.search(r"""\bwidth\s*=\s*['"]([\d.]+)""", root.group(0))
    if box:
        x, y, w, h = (float(v) for v in box.group(1).replace(",", " ").split())
        cx, cy = x + w / 2, y + h / 2
    else:
        cx = cy = float(size.group(1)) / 2 if size else 8
    end = text.rindex("</svg>")
    return (f'{text[:root.end()]}<g transform="translate({cx} {cy}) scale({scale}) translate({-cx} {-cy})"'
            f'{"" if opacity is None else f" opacity={chr(34)}{opacity}{chr(34)}"}>'
            f"{text[root.end():end]}</g>{text[end:]}")


def tray_variants(out: Path) -> int:
    count = 0
    for name, source, scale, *opacity in TRAY_VARIANTS:
        target = out / f"{name}.svg"
        if target.exists():
            continue
        text = (out / f"{source}.svg").resolve().read_text(encoding="utf-8")
        _ = target.write_text(_scaled(text, source, scale, opacity[0] if opacity else None), encoding="utf-8")
        count += 1
    for name, source, scale in DISABLED_VARIANTS:
        target = out / f"{name}.svg"
        if target.exists():
            continue
        text = (out / f"{source}.svg").resolve().read_text(encoding="utf-8")
        _ = target.write_text(_disabled(out, text, source, scale), encoding="utf-8")
        count += 1
    return count


# "Off" panel icons in elementary's own style for a disabled device
# (touchpad-disabled-symbolic, microphone-sensitivity-muted-symbolic): the
# glyph at half opacity, crossed by a full-opacity slash with a gap cut around
# it. The slash is the one from touchpad-disabled-symbolic, unchanged.
DISABLED_VARIANTS = [
    # (new name, elementary source, scale like its "on" version)
    ("status/symbolic/camera-off", "devices/symbolic/camera-web-symbolic", 0.85),
    # Sleep: elementary has no suspend art (system-suspend-symbolic is Breeze's),
    # so its clear-night moon stands for sleep; "inhibited" is sleep blocked.
    ("status/symbolic/system-suspend-inhibited", "status/symbolic/weather-clear-night-symbolic", MOON_SCALE),
]
DISABLED_OPACITY = 0.5  # as in elementary's touchpad-disabled and muted microphone
SLASH_SOURCE = "status/symbolic/touchpad-disabled-symbolic.svg"
SLASH_GAP = 1.5  # mask stroke width: 0.75 px clear on each side of the slash


def _slash(out: Path) -> str:
    """The slash <rect> attributes from elementary's touchpad-disabled icon."""
    rects = list(ET.parse(out / SLASH_SOURCE).getroot().iter("{http://www.w3.org/2000/svg}rect"))
    if len(rects) != 1:
        raise ValueError(f"{SLASH_SOURCE}: expected one slash <rect>, found {len(rects)}")
    keys = ("x", "y", "width", "height", "rx", "ry", "transform")
    return " ".join(f'{k}="{v}"' for k in keys if (v := rects[0].get(k)) is not None)


def _disabled(out: Path, text: str, source: str, scale: float) -> str:
    """The whole SVG drawing, scaled around its centre and dimmed, under the
    slash at the panel size (0.85, like the volume icons)."""
    root = _ROOT_RE.search(text)
    if root is None:
        raise ValueError(f"{source}: no <svg> element")
    if not re.search(r"""\bwidth\s*=\s*['"]16['"]""", root.group(0)):
        raise ValueError(f"{source}: expected a 16 px icon")
    slash = _slash(out)
    end = text.rindex("</svg>")
    return (f'{text[:root.end()]}'
            '<defs><mask id="slash-cut" maskUnits="userSpaceOnUse" x="0" y="0" width="16" height="16">'
            '<rect width="16" height="16" fill="#fff"/>'
            f'<g {PANEL_SCALE}><rect {slash} fill="#000" stroke="#000" stroke-width="{SLASH_GAP}"/></g></mask></defs>'
            f'<g mask="url(#slash-cut)" opacity="{DISABLED_OPACITY}">'
            f'<g transform="translate(8 8) scale({scale}) translate(-8 -8)">{text[root.end():end]}</g></g>'
            f'<g {PANEL_SCALE}><rect class="ColorScheme-Text" fill="currentColor" {slash}/></g>{text[end:]}')


# Devices the "Disks & Devices" applet can show in the panel: it asks for the
# most recently plugged-in device's icon with "-symbolic" added, so these are
# the monochrome icons Solid's device names reach. elementary draws them edge
# to edge (a 16x16 box for drives), bigger than the bell and update badge
# beside them, so they are scaled down in place like the tray's other icons.
# This also makes them slightly smaller where other apps ask for -symbolic
# device icons (GTK sidebars); Dolphin asks for the color ones.
PANEL_DEVICES = [
    "drive-removable-media", "drive-removable-media-usb", "drive-harddisk", "drive-harddisk-usb",
    "drive-harddisk-solidstate", "drive-harddisk-ieee1394", "drive-multidisk", "drive-optical",
    "media-optical", "media-flash", "media-floppy", "media-zip", "media-tape",
    "phone", "camera-photo", "multimedia-player",
]
# Other panel icons that Plasma applets ask for under elementary's own
# -symbolic names (Trash, Printers), drawn edge to edge too; scaled the same
# way, so GTK sidebars and dialogs get them slightly smaller as well.
PANEL_OWN = ["places/symbolic/user-trash-symbolic", "status/symbolic/user-trash-full-symbolic",
             "devices/symbolic/printer-symbolic"]


def devices(out: Path) -> int:
    """Scale the panel devices, each real file once (links follow). The
    applet's own icon, device-notifier, links to the removable drive."""
    done: set[Path] = set()
    for rel in [f"devices/symbolic/{name}-symbolic" for name in PANEL_DEVICES] + PANEL_OWN:
        real = (out / f"{rel}.svg").resolve()
        if real in done or not real.is_relative_to(out.resolve()):
            continue
        _ = real.write_text(_scaled(real.read_text(encoding="utf-8"), real.name, 0.85), encoding="utf-8")
        done.add(real)
    return len(done)


def disk_quota(out: Path) -> int:
    """Panel icons for the Disk Quota applet, from the panel drive that
    devices() has already scaled: high and critical carry the Wi-Fi "limited"
    badge (emblem-important-symbolic) in the lower right, yellow and red, cut
    into the drive with a gap because the drive fills its box. Normal and low
    use the plain drive (kde-aliases.txt); elementary has no fill levels."""
    drive = (out / "devices/symbolic/drive-harddisk-symbolic.svg").resolve().read_text(encoding="utf-8")
    badge = _path_data(out / "emblems/symbolic/emblem-important-symbolic.svg")
    count = 0
    for name, cls in (("disk-quota-high", "ColorScheme-NeutralText"), ("disk-quota-critical", "ColorScheme-NegativeText")):
        target = out / "status/symbolic" / f"{name}.svg"
        if not target.exists():
            _ = target.write_text(_badged(drive, "drive-harddisk-symbolic.svg", badge, cls), encoding="utf-8")
            count += 1
    return count


def _badged(text: str, source: str, badge: str, cls: str) -> str:
    """A 16 px symbolic icon with a corner badge (path data `badge`, drawn in
    `cls`) in the lower right, cut into the icon with a gap so it reads where
    the icon fills its box. Badge circle: centre 12.5, radius ~3.1 (16 px *
    BADGE scale); the cut has radius 4."""
    root = _ROOT_RE.search(text)
    if root is None:
        raise ValueError(f"{source}: no <svg> element")
    end = text.rindex("</svg>")
    return (f'{text[:root.end()]}'
            '<defs><mask id="badge-cut" maskUnits="userSpaceOnUse" x="0" y="0" width="16" height="16">'
            '<rect width="16" height="16" fill="#fff"/><circle cx="12.5" cy="12.5" r="4" fill="#000"/>'
            f'</mask></defs><g mask="url(#badge-cut)">{text[root.end():end]}</g>'
            f'\n  <g {BADGE}><path class="{cls}" fill="currentColor" d="{badge}"/></g>{text[end:]}')


# Folders with a purpose (folder-encrypted, folder-games...; Dolphin's places,
# KIO's special folders, Plasma Vaults). elementary draws its own (documents,
# download, remote...) at 32 px and up as the tan folder with a glyph engraved
# on the front: the glyph in dark brown at 0.6 opacity over a white copy 1 px
# lower at 0.3. These are made the same way from elementary's symbolic glyphs.
# ENGRAVE is the glyph box per size (side, centre x, centre y), measured on
# elementary's folder-download (a glyph that fills its box). At 16 and 24 px
# elementary draws other art instead of a folder and never engraves; there the
# boxes are larger than the 32 px proportions (8 and 11 px, not 6 and 9) so
# the glyphs stay legible.
FOLDER_GLYPHS = {
    "folder-encrypted": "status/symbolic/changes-prevent-symbolic",    # padlock
    "folder-locked": "status/symbolic/changes-prevent-symbolic",
    "folder-decrypted": "status/symbolic/changes-allow-symbolic",      # open padlock
    "folder-important": "emblems/symbolic/emblem-important-symbolic",
    "folder-games": "devices/symbolic/input-gaming-symbolic",
    "folder-development": "apps/symbolic/utilities-terminal-symbolic",
    "folder-mail": "places/symbolic/mail-mailbox-symbolic",           # no envelope glyph
    "folder-print": "devices/symbolic/printer-symbolic",
    "folder-tar": "mimes/symbolic/package-x-generic-symbolic",
    "folder-bookmark": "status/symbolic/starred-symbolic",           # elementary's bookmarks are stars
    "folder-temp": "categories/symbolic/preferences-system-time-symbolic",  # clock, as Breeze
}
ENGRAVE = {"16": (8, 8, 10), "24": (11, 12, 15), "32": (12, 16, 20), "48": (18, 24, 30),
           "64": (24, 32, 40), "128": (48, 64, 81)}
ENGRAVE_INK = ('fill="#7e5514" opacity="0.6"', 'fill="#ffffff" opacity="0.3"')  # glyph, highlight
SVG_NS = "{http://www.w3.org/2000/svg}"


def _glyph(svg_file: Path) -> tuple[str, float]:
    """All path shapes of a symbolic icon, without their own fills, and the
    width of its viewBox (printer-symbolic draws in 0..4.23)."""
    root = ET.parse(svg_file.resolve()).getroot()
    box = root.get("viewBox")
    width = float(box.replace(",", " ").split()[2]) if box else float(root.get("width", "16"))
    shapes: list[str] = []
    for e in root.iter(f"{SVG_NS}path"):
        d = " ".join((e.get("d") or "").split())
        if not d:
            continue
        rule = f' fill-rule="{r}"' if (r := e.get("fill-rule")) else ""
        transform = f' transform="{t}"' if (t := e.get("transform")) else ""
        shapes.append(f'<path{rule}{transform} d="{d}"/>')
    if not shapes:
        raise ValueError(f"{svg_file}: no path shapes")
    return "".join(shapes), width


def folder_glyphs(out: Path) -> int:
    """Engraved folders for FOLDER_GLYPHS, one per size elementary draws its
    folder in. Run before devices(), which scales printer-symbolic in place."""
    count = 0
    glyphs = {name: _glyph(out / f"{rel}.svg") for name, rel in FOLDER_GLYPHS.items()}
    for size, (side, cx, cy) in ENGRAVE.items():
        folder = (out / "places" / size / "folder.svg").resolve().read_text(encoding="utf-8")
        end = folder.rindex("</svg>")
        for name, (shapes, width) in glyphs.items():
            target = out / "places" / size / f"{name}.svg"
            if target.exists():
                continue
            s = side / width
            place = f'transform="translate({cx - side / 2} {cy - side / 2}) scale({s:.6g})"'
            ink, light = ENGRAVE_INK
            engraving = (f'\n  <g {light}><g transform="translate(0 1)"><g {place}>{shapes}</g></g></g>'
                         f'\n  <g {ink}><g {place}>{shapes}</g></g>\n')
            _ = target.write_text(folder[:end] + engraving + folder[end:], encoding="utf-8")
            count += 1
    return count


# Monochrome folders with a badge, for the Vaults applet in the panel
# (plasmavault-symbolic, kde-aliases.txt) and the same names in sidebars:
# elementary's folder-symbolic with the Wi-Fi icons' padlock / warning badge.
FOLDER_BADGES = {
    "folder-encrypted-symbolic": ("status/symbolic/changes-prevent-symbolic", "ColorScheme-Text"),
    "folder-locked-symbolic": ("status/symbolic/changes-prevent-symbolic", "ColorScheme-Text"),
    "folder-decrypted-symbolic": ("status/symbolic/changes-allow-symbolic", "ColorScheme-Text"),
    "folder-important-symbolic": ("emblems/symbolic/emblem-important-symbolic", "ColorScheme-NeutralText"),
}


def folder_badges(out: Path) -> int:
    folder = (out / "places/symbolic/folder-symbolic.svg").resolve().read_text(encoding="utf-8")
    count = 0
    for name, (badge, cls) in FOLDER_BADGES.items():
        target = out / "places/symbolic" / f"{name}.svg"
        if not target.exists():
            _ = target.write_text(_badged(folder, "folder-symbolic.svg", _path_data(out / f"{badge}.svg"), cls),
                                  encoding="utf-8")
            count += 1
    return count


def half_star(out: Path) -> int:
    """rating-half (Get New Stuff ratings): the left half of elementary's gold
    starred and the right half of non-starred-symbolic, the outline the
    unrated star uses (kde-aliases.txt), so it shows on dark backgrounds too.
    KDE's own rating painter draws half stars the same way from those two
    icons. elementary's semi-starred has a dark grey empty half, nearly
    invisible on dark themes. Both stars share the same 16 px geometry.
    Masks, not clip-path: QtSvg ignored clip-path on these groups."""
    target = out / "status/16/rating-half.svg"
    if target.exists():
        return 0
    gold = (out / "status/16/starred.svg").resolve().read_text(encoding="utf-8")
    root = _ROOT_RE.search(gold)
    if root is None:
        raise ValueError("starred.svg: no <svg> element")
    inner = re.sub(r"<metadata\b.*?</metadata>", "", gold[root.end():gold.rindex("</svg>")], flags=re.DOTALL)
    outline = _path_data(out / "status/symbolic/non-starred-symbolic.svg")
    _ = target.write_text((
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
        ' width="16" height="16" viewBox="0 0 16 16">'
        f'\n  <defs>{STYLESHEET}'
        '<mask id="half-left" maskUnits="userSpaceOnUse" x="0" y="0" width="16" height="16">'
        '<rect width="8" height="16" fill="#fff"/></mask>'
        '<mask id="half-right" maskUnits="userSpaceOnUse" x="0" y="0" width="16" height="16">'
        '<rect x="8" width="8" height="16" fill="#fff"/></mask></defs>'
        f'\n  <g mask="url(#half-left)">{inner}</g>'
        f'\n  <g mask="url(#half-right)"><path class="ColorScheme-Text" fill="currentColor" d="{outline}"/></g>'
        '\n</svg>\n'), encoding="utf-8")
    return 1


def list_remove(out: Path) -> int:
    """list-remove-symbolic: elementary draws only a color minus (list-remove)
    and its symbolic plus is tab-new-symbolic (list-add-symbolic is aliased to
    it). The minus is that plus's horizontal bar: same length, thickness and
    position, so the two match in a row of buttons."""
    d = _path_data(out / "actions/symbolic/tab-new-symbolic.svg")
    pairs: list[tuple[str, str]] = re.findall(r"(-?[\d.]+)[ ,]+(-?[\d.]+)", d)
    pts = [(float(x), float(y)) for x, y in pairs]
    left, right = min(x for x, _ in pts), max(x for x, _ in pts)
    bar = sorted({y for x, y in pts if x == left})
    if len(bar) != 2:
        raise ValueError(f"tab-new-symbolic: expected a plus with one bar at x={left}, found y={bar}")
    return _write(out, "actions/symbolic/list-remove-symbolic.svg",
                  (f'\n  <path class="ColorScheme-Text" fill="currentColor" '
                   f'd="M {left} {bar[0]} L {right} {bar[0]} L {right} {bar[1]} L {left} {bar[1]} Z"/>'))


def chevrons(out: Path) -> int:
    """arrow-<direction>-symbolic: the tray's "show hidden icons" arrow, also
    used on expanders and drop-downs. elementary has only bold go-* arrows, so
    this is a chevron with round ends, 2 px thick. A filled outline, not a
    stroke: GTK fills every path of a -symbolic icon. The four are one shape
    turned around the icon's center, because Plasma cross-fades and rotates
    between opposite ones."""
    k = 0.5 ** 0.5  # offset of a 45-degree edge, 1 px from the center line
    # (command, x, y) from the center, pointing up, clockwise
    shape = [("M", -4 - k, 2 - k), ("L", -k, -2 - k), ("A", k, -2 - k), ("L", 4 + k, 2 - k),
             ("A", 4 - k, 2 + k), ("L", 0, -2 + 2 * k), ("L", -4 + k, 2 + k), ("A", -4 - k, 2 - k)]
    count = 0
    for name, cos, sin in (("up", 1, 0), ("right", 0, 1), ("down", -1, 0), ("left", 0, -1)):
        d = " ".join(f"{'A 1 1 0 0 1' if cmd == 'A' else cmd} "
                     f"{8 + x * cos - y * sin:.3f} {8 + x * sin + y * cos:.3f}" for cmd, x, y in shape)
        count += _write(out, f"actions/symbolic/arrow-{name}-symbolic.svg",
                        f'\n  <path class="ColorScheme-Text" fill="currentColor" d="{d} Z"/>')
    return count


def app_grid(out: Path) -> int:
    """start-here-kde-symbolic, the application launcher: a 3x3 grid of rounded
    squares in the weight of the chevrons. elementary's own start-here is a
    magnifier. The other start-here-kde* names link here (kde-aliases.txt)."""
    cells = (2, 6.5, 11)
    body = "".join(f'\n  <rect class="ColorScheme-Text" fill="currentColor" x="{x}" y="{y}" width="3" height="3" rx="1"/>'
                   for y in cells for x in cells)
    return _write(out, "places/symbolic/start-here-kde-symbolic.svg", body)


PANEL_SCALE = 'transform="translate(8 8) scale(0.85) translate(-8 -8)"'  # like the volume icons


def _panel(d: str, opacity: float | None = None) -> str:
    """One elementary shape in the text colour, scaled for the panel."""
    op = "" if opacity is None else f' opacity="{opacity}"'
    return f'\n  <g {PANEL_SCALE}{op}><path class="ColorScheme-Text" fill="currentColor" d="{d}"/></g>'


def _with_dot(d: str, cx: float, cy: float, r: float = 2.5, gap: float = 1.0) -> str:
    """The shape for the panel with a red status dot, cut out of the shape with
    a gap around it so it reads on dark and light panels alike."""
    return ('\n  <mask id="cut" maskUnits="userSpaceOnUse" x="0" y="0" width="16" height="16">'
            '<rect width="16" height="16" fill="#fff"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r + gap}" fill="#000"/></mask>'
            f'\n  <g mask="url(#cut)">{_panel(d)}</g>'
            f'\n  <circle class="ColorScheme-NegativeText" fill="currentColor" cx="{cx}" cy="{cy}" r="{r}"/>')


def updates(out: Path) -> int:
    """Panel icons for Discover's update notifier, one family for every state.
    elementary's badge (software-update-available-symbolic) is drawn edge to
    edge (16x16 px, solid) and its urgent version is the same badge in solid
    red, so it looked heavy beside the tray's other icons, and the states it
    did not cover (none, reboot) fell back to Breeze's line art. Here: the badge
    scaled like the volume icons; dimmed when there is nothing to install; for
    security updates a red dot cut into its lower right corner (the badge stays
    in the text colour); reboot-required is elementary's restart arc around
    the badge's arrow."""
    badge = _path_data(out / "status/symbolic/software-update-available-symbolic.svg")
    arrow = re.split(r"(?<=[zZ])\s*(?=[mM])", badge)[1]
    arc = _path_data(out / "actions/symbolic/system-reboot-symbolic.svg")
    reboot = (f'\n  <g {PANEL_SCALE}><path class="ColorScheme-Text" fill="currentColor" d="{arc}"/>'
              f'<g transform="translate(8 8) scale(0.9) translate(-8 -8)">'
              f'<path class="ColorScheme-Text" fill="currentColor" d="{arrow}"/></g></g>')
    return (_write(out, "status/symbolic/update-none.svg", _panel(badge, DIM))
            + _write(out, "status/symbolic/update-low.svg", _panel(badge))
            + _write(out, "status/symbolic/update-medium.svg", _panel(badge))
            + _write(out, "status/symbolic/update-high.svg", _with_dot(badge, 12.5, 12.5))
            + _write(out, "status/symbolic/system-reboot-update.svg", reboot))


def notifications(out: Path) -> int:
    """Panel icons for the notifications applet. elementary's bell is 16 px
    tall, taller than its tray neighbours, and its "new" version is a different,
    tilted bell with a large red dot, so the icon jumped when a notification
    arrived. Here the same upright bell is used for every state, scaled like
    the others: plain when idle, with a small red dot cut into its upper right
    when there are unread notifications (elementary's colour for new), and
    elementary's crossed-out bell when Do Not Disturb is on."""
    bell = _path_data(out / "status/symbolic/notification-symbolic.svg")
    off = (out / "status/symbolic/notification-disabled-symbolic.svg").read_text(encoding="utf-8")
    root = _ROOT_RE.search(off)
    if root is None:
        raise ValueError("notification-disabled-symbolic.svg: no <svg> element")
    end = off.rindex("</svg>")
    count = (_write(out, "status/symbolic/notification-inactive.svg", _panel(bell))
             + _write(out, "status/symbolic/notification-active.svg", _with_dot(bell, 12.5, 3.5)))
    target = out / "status/symbolic/notification-disabled.svg"
    if not target.exists():
        _ = target.write_text(f'{off[:root.end()]}<g {PANEL_SCALE}>{off[root.end():end]}</g>{off[end:]}',
                              encoding="utf-8")
        count += 1
    return count


def brightness(out: Path) -> int:
    """Panel versions of elementary's display-brightness-symbolic. The original
    is a hollow ring with hairline rays (15x15 px, 14% ink), which reads as
    thin and faint beside the solid Wi-Fi, bell and battery icons. Here the
    ring's inner circle is dropped (solid disc), the rays get a 0.5 px outline
    in the same colour (1 -> 1.5 px), and the drawing, centred at (7.5, 8.5) in
    the original, is moved to the centre. brightness-low dims the rays."""
    disc, rays = sun_shapes(out)

    def sun(ray_opacity: float | None) -> str:
        op = "" if ray_opacity is None else f' opacity="{ray_opacity}"'
        return ('\n  <g transform="translate(0.5 -0.5)">'
                f'<path class="ColorScheme-Text" fill="currentColor" d="{disc}"/>'
                f'<path class="ColorScheme-Text" fill="currentColor" stroke="currentColor" '
                f'stroke-width="0.5" stroke-linejoin="round"{op} d="{rays}"/></g>')
    return (_write(out, "status/symbolic/brightness-high.svg", sun(None))
            + _write(out, "status/symbolic/brightness-low.svg", sun(DIM)))


def sun_shapes(out: Path) -> tuple[str, str]:
    """(solid disc, rays) path data from elementary's display-brightness-symbolic."""
    d = _path_data(out / "status/symbolic/display-brightness-symbolic.svg")
    subpaths = re.split(r"(?<=[zZ])\s*(?=[mM])", d)
    radii = {i: float(m.group(1)) for i, s in enumerate(subpaths)
             if (m := re.search(r"A ([\d.]+) \1 0 0 [01] ", s)) and float(m.group(1)) > 1}
    if len(radii) != 2:
        raise ValueError(f"display-brightness-symbolic: expected a ring of 2 circles, found {len(radii)}")
    disc = subpaths[max(radii, key=lambda i: radii[i])]  # the smaller circle (the hole) is left out
    rays = " ".join(s for i, s in enumerate(subpaths) if i not in radii)
    return disc, rays


# Folder colors (Dolphin's "Assign folder color" menu, folder-<color> names):
# elementary's folder is tan, drawn with four tan tones (front gradient light
# and mid, back panel, outline). Each color swaps those for four tones of the
# same elementary palette color (Granite's 100/300/500/700 steps), keeping
# the paper, highlights and shadows; one icon per size elementary draws.
FOLDER_TONES = ("#efdfc4", "#e7c591", "#b6802e", "#987124")
FOLDER_COLORS = {
    "blue": ("#8cd5ff", "#64baff", "#3689e6", "#0d52bf"),     # blueberry
    "green": ("#d1ff82", "#9bdb4d", "#68b723", "#3a9104"),    # lime
    "red": ("#ff8c82", "#ed5353", "#c6262e", "#a10705"),      # strawberry
    "orange": ("#ffc27d", "#ffa154", "#f37329", "#cc3b02"),   # orange
    "yellow": ("#fff394", "#ffe16b", "#f9c440", "#d48e15"),   # banana
    "violet": ("#e4c6fa", "#cd9ef7", "#a56de2", "#7239b3"),   # grape
    "magenta": ("#fe9ab8", "#f4679d", "#de3e80", "#bc245d"),  # bubblegum
    "cyan": ("#89ffdd", "#43d6b5", "#28bca3", "#0e9a83"),     # mint
    "brown": ("#a3907c", "#8a715e", "#715344", "#57392d"),    # cocoa
    "grey": ("#d4d4d4", "#abacae", "#7e8087", "#555761"),     # silver
    "black": ("#666666", "#4d4d4d", "#333333", "#1a1a1a"),    # black
}


def folder_colors(out: Path) -> int:
    count = 0
    for size_dir in sorted(d for d in (out / "places").iterdir() if d.name.isdigit()):
        source = size_dir / "folder.svg"
        if not source.exists():
            continue
        text = source.resolve().read_text(encoding="utf-8")
        found = [t for t in FOLDER_TONES if re.search(t, text, re.IGNORECASE)]
        if len(found) < 3:
            raise ValueError(f"{source}: expected elementary's tan folder tones, found {found}")
        for color, tones in FOLDER_COLORS.items():
            target = size_dir / f"folder-{color}.svg"
            if target.exists():
                continue
            recolored = text
            for old, new in zip(FOLDER_TONES, tones, strict=True):
                recolored = re.sub(old, new, recolored, flags=re.IGNORECASE)
            _ = target.write_text(recolored, encoding="utf-8")
            count += 1
    return count
