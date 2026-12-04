"""How often installed KDE software references each Breeze icon name.

    python3 -I dev/usage.py [OUT.tsv]      (default reports/usage.tsv)

Writes name<TAB>score<TAB>sources, score = number of distinct components
(applet, KCM, library, .desktop file...) naming the icon.
- Text files (QML, .desktop, JSON, notifyrc, kxmlgui .rc...): names in icon
  fields (Icon=, iconName, icon.name, source:, "Icon": ...) plus any quoted
  dashed string equal to a Breeze name.
- Binaries (Plasma applets/KCMs/KF6 plugins, KF6 and Plasma libraries, main
  apps): `strings` in ASCII and UTF-16 (compiled QML stores UTF-16), lines
  equal to a dashed Breeze name. One-word names are skipped there (too many
  false hits like "view" or "list"), so they can rank too low.
Limits: names built at runtime ("battery-" + level) are not found; Qt6 plugin
metadata is CBOR, so KCM icons come from the kcm_*.desktop files.
"""
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BREEZE = Path("/usr/share/icons/breeze")
names = {f.stem for f in BREEZE.glob("*/*/*.svg")}
dashed = {n for n in names if "-" in n}

ICON_CTX = re.compile(
    r'(?:^Icon\s*=\s*|IconName\s*=\s*|icon(?:\.name|\.source|Name|Source)?\s*:\s*|source\s*:\s*|'
    r'"Icon"\s*:\s*|"icon"\s*:\s*|fromTheme\(\s*)["\']?([A-Za-z0-9_.+-]+)', re.MULTILINE)
QUOTED = re.compile(r'["\']([A-Za-z0-9_.+-]+-[A-Za-z0-9_.+-]+)["\']')
TEXT_ROOTS = [
    "/usr/share/plasma", "/usr/share/kservices6", "/usr/share/kservices5",
    "/usr/share/applications", "/usr/share/knotifications6", "/usr/share/kxmlgui5",
    "/usr/lib64/qt6/qml/org/kde", "/usr/share/kio", "/usr/share/solid",
    "/usr/share/dolphin", "/usr/share/konsole", "/usr/share/kate", "/usr/share/discover",
    "/usr/share/kinfocenter", "/usr/share/systemsettings", "/usr/share/kpackage",
    "/usr/share/kwin", "/usr/share/desktop-directories",
]
TEXT_EXT = {".qml", ".js", ".desktop", ".json", ".notifyrc", ".rc", ".ui", ".xml", ".mjs", ".directory"}
PLUGINS = "/usr/lib64/qt6/plugins"
BIN_ROOTS = [f"{PLUGINS}/{d}" for d in ("plasma", "kf6", "dolphin", "discover", "discover-notifier",
                                         "ktexteditor", "konsoleplugins", "kcms", "kwin", "kdeconnect",
                                         "plasmacalendarplugins")] + ["/usr/lib64/qt6/qml/org/kde"]
LIB_RE = re.compile(r"lib(KF6|plasma|Plasma|dolphin|konsole|kate|Discover|discover|kworkspace|taskmanager|"
                    r"notificationmanager|kscreen|powerdevil|PW|kcm|KPipeWire|spectacle|systemsettings)")
APPS = ["plasmashell", "systemsettings", "dolphin", "kate", "kwrite", "konsole", "spectacle",
        "plasma-discover", "kwin_wayland", "krunner", "ksplashqml", "plasma-systemmonitor",
        "kinfocenter", "ark", "gwenview", "okular", "kdeconnect-app"]


def label(path: str) -> str:
    for pre, tag in [("/usr/share/applications/", "app:"), ("/usr/share/plasma/plasmoids/", "plasmoid:"),
                     ("/usr/lib64/qt6/qml/org/kde/", "qml:"), ("/usr/share/plasma/", "plasma:"),
                     (f"{PLUGINS}/plasma/applets/", "applet:"), (f"{PLUGINS}/plasma/kcms/", "kcm:"),
                     (f"{PLUGINS}/", "plugin:"), ("/usr/lib64/", "lib:"), ("/usr/bin/", "bin:"),
                     ("/usr/share/", "")]:
        if path.startswith(pre):
            rest = path[len(pre):]
            if tag in ("plasma:", "plugin:", "kcm:", ""):
                rest = "/".join(rest.split("/")[:2])
            elif tag in ("plasmoid:", "qml:"):
                rest = rest.split("/")[0]
            elif tag == "app:":
                rest = rest.removesuffix(".desktop")
            else:
                rest = rest.split(".so")[0]
            return tag + rest
    return path


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "reports" / "usage.tsv"
    uses: defaultdict[str, set[str]] = defaultdict(set)
    for root in TEXT_ROOTS:
        for dp, _, fs in os.walk(root):
            for f in fs:
                if os.path.splitext(f)[1] not in TEXT_EXT:
                    continue
                path = os.path.join(dp, f)
                try:
                    txt = Path(path).read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                found = {m for m in ICON_CTX.findall(txt) if m in names}
                if not path.endswith(".desktop"):
                    found |= {m for m in QUOTED.findall(txt) if m in names}
                for n in found:
                    uses[n].add(label(path))
    bins = [os.path.join(dp, f) for r in BIN_ROOTS for dp, _, fs in os.walk(r) for f in fs if f.endswith(".so")]
    bins += [str(p) for p in Path("/usr/lib64").glob("lib*.so.6*") if not p.is_symlink() and LIB_RE.match(p.name)]
    bins += [f"/usr/bin/{b}" for b in APPS if os.path.exists(f"/usr/bin/{b}")]
    for b in sorted(set(bins)):
        text = ""
        for enc in (["-n", "4"], ["-el", "-n", "4"]):
            text += subprocess.run(["strings", *enc, b], check=False, capture_output=True, text=True, errors="ignore").stdout + "\n"
        lab = label(b)
        for line in set(text.splitlines()):
            if line in dashed:
                uses[line].add(lab)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for n, src in sorted(uses.items()):
            srcs = sorted(src)
            fh.write(f"{n}\t{len(srcs)}\t{', '.join(srcs[:4])}{' …' if len(srcs) > 4 else ''}\n")
    print(f"{out}: {len(uses)} names referenced; {len(bins)} binaries scanned")


main()
