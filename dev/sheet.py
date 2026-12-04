"""Contact sheet: Breeze icon next to a candidate elementary target, on light
and dark backgrounds, to judge an alias before writing the rule.

    .venv/bin/python -I dev/sheet.py PAIRS.txt OUT.png [SIZE] [--theme DIR]

PAIRS.txt: one "breeze-name [target-name]" per line (# comments allowed);
target defaults to the same name, looked up in --theme (default
Elementary-KDE, so build first). Each row: name | Breeze light, dark |
target light, dark | target name ("MISSING" when not in the theme).
Symbolic icons are drawn in Breeze's text color for each background, the way
KDE recolors the current-color-scheme stylesheet. Read OUT.png to look at it.
"""
import os
import re
import sys
from pathlib import Path

_ = os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

REPO = Path(__file__).resolve().parent.parent
BREEZE = Path("/usr/share/icons/breeze")
PREF = ["22", "24", "16", "32", "symbolic", "48", "64"]


def find(root: Path, name: str) -> Path | None:
    hits = [h for h in root.glob(f"*/*/{name}.svg") if "@" not in h.parent.parent.name and h.exists()]
    hits.sort(key=lambda p: PREF.index(p.parent.name) if p.parent.name in PREF else 99)
    return hits[0] if hits else None


def svg_for(path: Path, dark: bool) -> QByteArray:
    data = path.read_bytes()
    fg = b"#fcfcfc" if dark else b"#232629"
    data = re.sub(rb"(\.ColorScheme-Text\s*\{[^}]*color:\s*)#[0-9a-fA-F]{3,6}", rb"\1" + fg, data)
    return QByteArray(data)


def main() -> None:
    args = sys.argv[1:]
    theme = REPO / "Elementary-KDE"
    if "--theme" in args:
        i = args.index("--theme")
        theme = Path(args[i + 1])
        del args[i:i + 2]
    pairs, out = Path(args[0]), args[1]
    size = int(args[2]) if len(args) > 2 else 22
    _app = QGuiApplication([])
    rows = [ln.split() for ln in pairs.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    cell, pad, namew = size + 10, 6, 330
    img = QImage(namew * 2 + cell * 4 + pad * 6, (cell + pad) * len(rows) + pad, QImage.Format.Format_ARGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    p.setFont(QFont("Sans", 9))
    for i, row in enumerate(rows):
        bn, tn = row[0], row[1] if len(row) > 1 else row[0]
        y = pad + i * (cell + pad)
        p.setPen(QColor("#000"))
        p.drawText(QRectF(pad, y, namew, cell), Qt.AlignmentFlag.AlignVCenter, bn)
        x = namew + pad
        for src, name in ((BREEZE, bn), (theme, tn)):
            f = find(src, name)
            for dark in (False, True):
                p.fillRect(QRectF(x, y, cell, cell), QColor("#202326" if dark else "#eff0f1"))
                if f:
                    QSvgRenderer(svg_for(f, dark)).render(p, QRectF(x + 5, y + 5, size, size))
                x += cell
            x += pad
        p.setPen(QColor("#000"))
        p.drawText(QRectF(x, y, namew, cell), Qt.AlignmentFlag.AlignVCenter,
                   tn + ("" if find(theme, tn) else "  (MISSING)"))
    _ = p.end()
    _ = img.save(out)
    print(out, len(rows), "rows")


main()
