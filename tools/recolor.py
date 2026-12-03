#!/usr/bin/env python3
"""Convert elementary's GTK-style symbolic recoloring to KDE's ColorScheme classes.

elementary marks recolorable paths with   fill='url(#gpa:foreground) #555761'
(a GTK/librsvg-only convention). Plasma's KIconLoader instead looks for a
<style id="current-color-scheme"> element and rewrites the colors of the
.ColorScheme-* classes, which the paths consume through fill="currentColor".

Usage as a script:  recolor.py FILE.svg [FILE.svg ...]   (rewrites in place)
"""
import re
import sys

# gpa palette name -> KDE color-scheme class
GPA_TO_CLASS = {
    "foreground": "ColorScheme-Text",
    "warning": "ColorScheme-NeutralText",
    "error": "ColorScheme-NegativeText",
    "success": "ColorScheme-PositiveText",
    "accent": "ColorScheme-Highlight",
}

# Hard-coded colors found in symbolic icons that should still follow the scheme.
# Applied only to *-symbolic files and files that already use gpa colors.
LITERAL_TO_CLASS = {
    "#555761": "ColorScheme-Text",
    "rgb(85,87,97)": "ColorScheme-Text",
    "#666666": "ColorScheme-Text",  # process-stop-symbolic (24px)
    "#bebebe": "ColorScheme-Text",  # audio-x-generic-symbolic (48/64px)
    "rgb(249,196,64)": "ColorScheme-NeutralText",  # mail-important-symbolic
    "#f9c440": "ColorScheme-NeutralText",
    "rgb(0,157,255)": "ColorScheme-Highlight",  # mail-unread-symbolic dot
    "rgb(100,186,255)": "ColorScheme-Highlight",  # weather-showers-* drops
}

# Fallback colors, used by renderers that ignore KDE's stylesheet injection.
# They are elementary's own palette values, so the icons look unchanged there.
STYLESHEET = (
    '<style type="text/css" id="current-color-scheme">'
    ".ColorScheme-Text{color:#555761;}"
    ".ColorScheme-NeutralText{color:#f9c440;}"
    ".ColorScheme-NegativeText{color:#c6262e;}"
    ".ColorScheme-PositiveText{color:#68b723;}"
    ".ColorScheme-Highlight{color:#3689e6;}"
    "</style>"
)

TAG_RE = re.compile(r"<(?![/!?])[A-Za-z][^>]*>", re.DOTALL)
GPA_ATTR_RE = re.compile(r"""\b(fill|stroke)\s*=\s*(['"])url\(#gpa:([a-z]+)\)[^'"]*\2""")
LITERAL_ATTR_RE = re.compile(r"""\b(fill|stroke)\s*=\s*(['"])\s*([^'"]+?)\s*\2""")
STYLE_ATTR_RE = re.compile(r"""\bstyle\s*=\s*(['"])(.*?)\1""", re.DOTALL)
STYLE_PAINT_RE = re.compile(r"(?<![-\w])(fill|stroke)\s*:\s*([^;]+)")
CLASS_ATTR_RE = re.compile(r"""\sclass\s*=\s*(['"])(.*?)\1""", re.DOTALL)
COLOR_ATTR_RE = re.compile(r"""\scolor\s*=\s*(['"]).*?\1""", re.DOTALL)
SVG_OPEN_RE = re.compile(r"<svg\b[^>]*>", re.DOTALL)


def _norm(color: str) -> str:
    return re.sub(r"\s+", "", color).lower()


def _literal_class(color: str) -> str | None:
    return LITERAL_TO_CLASS.get(_norm(color))


def _set_class(tag: str, cls: str) -> str:
    """Replace the tag's class attribute (elementary's own class names are
    meaningless outside GTK) or add one before the tag closes."""
    tag = COLOR_ATTR_RE.sub("", tag)
    if CLASS_ATTR_RE.search(tag):
        return CLASS_ATTR_RE.sub(f' class="{cls}"', tag, count=1)
    end = -2 if tag.endswith("/>") else -1
    return f'{tag[:end].rstrip()} class="{cls}"{tag[end:]}'


def _convert_tag(tag: str, allow_literals: bool) -> str:
    cls: str | None = None

    def gpa_sub(m: re.Match[str]) -> str:
        nonlocal cls
        mapped = GPA_TO_CLASS.get(m.group(3))
        if mapped is None:
            return m.group(0)
        cls = cls or mapped
        return f'{m.group(1)}="currentColor"'

    tag = GPA_ATTR_RE.sub(gpa_sub, tag)

    if allow_literals:
        def literal_sub(m: re.Match[str]) -> str:
            nonlocal cls
            mapped = _literal_class(m.group(3))
            if mapped is None:
                return m.group(0)
            cls = cls or mapped
            return f'{m.group(1)}="currentColor"'

        tag = LITERAL_ATTR_RE.sub(literal_sub, tag)

        def style_sub(m: re.Match[str]) -> str:
            def paint_sub(pm: re.Match[str]) -> str:
                nonlocal cls
                mapped = _literal_class(pm.group(2))
                if mapped is None:
                    return pm.group(0)
                cls = cls or mapped
                return f"{pm.group(1)}:currentColor"

            body = STYLE_PAINT_RE.sub(paint_sub, m.group(2))
            # a style-level color: would override the class color
            body = re.sub(r"(?<![-\w])color\s*:\s*[^;]+;?", "", body) if cls else body
            return f"style={m.group(1)}{body}{m.group(1)}"

        tag = STYLE_ATTR_RE.sub(style_sub, tag)

    return _set_class(tag, cls) if cls else tag


def convert(svg_text: str, symbolic: bool) -> tuple[str, bool]:
    """Return (new_text, changed). `symbolic` enables the literal-color table."""
    uses_gpa = "url(#gpa:" in svg_text
    if not uses_gpa and not symbolic:
        return svg_text, False

    allow_literals = symbolic or uses_gpa
    out = TAG_RE.sub(lambda m: _convert_tag(m.group(0), allow_literals), svg_text)
    if out == svg_text:
        return svg_text, False

    if 'id="current-color-scheme"' not in out:
        m = SVG_OPEN_RE.search(out)
        if not m:
            raise ValueError("no <svg> element")
        out = f"{out[:m.end()]}\n  <defs>{STYLESHEET}</defs>{out[m.end():]}"
    return out, True


def convert_file(path: str) -> bool:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new, changed = convert(text, path.endswith("-symbolic.svg"))
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            _ = f.write(new)
    return changed


def main(argv: list[str]) -> None:
    changed = sum(convert_file(p) for p in argv[1:])
    print(f"recolored {changed} of {len(argv) - 1} files")


if __name__ == "__main__":
    main(sys.argv)
