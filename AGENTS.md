# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A repackaging of upstream [elementary icons](https://github.com/elementary/icons) for KDE Plasma. A Python build (`tools/`) turns elementary's GTK/meson source tree into three themes, which are **generated output but committed to git**:

- `Elementary-KDE/`: full-color action icons and a colorful tray
- `Elementary-KDE-Mono/`: same, but action icons swapped for elementary's `-symbolic` twins and a monochrome tray, so toolbars and panel follow the color scheme
- `Elementary-KDE-Cursors/`: elementary cursors as a Plasma 6 cursor theme (SVG + Xcursor)

`icons/` is a git-ignored clone of upstream (`git@github.com:elementary/icons.git`) and is the build input. `reports/` is git-ignored (fallback report and screenshots).

Never hand-edit files in the three output folders. Change `tools/` (or `tools/kde-aliases.txt`) and rebuild. The build wipes and recreates each output folder; `fresh_dir` refuses to delete a folder without the `.elementary-kde-build` marker.

## Commands

Tooling is managed with mise (Python 3.14, project venv in `.venv`):

```sh
mise install && mise run setup   # create .venv, install PySide6-Essentials
mise run build                   # python -I tools/build.py
mise run install                 # build, then copy to ~/.local/share/icons and cursors to ~/.icons; clears the KDE icon cache
```

`tools/build.py` options: `--src` (default `icons`), `--out-dir` (default repo root), `--breeze` (default `/usr/share/icons/breeze`), `--breeze-cursors` (default `/usr/share/icons/breeze_cursors`). The build reads the installed Breeze themes and `/usr/share/mime`, so those must exist on the machine.

`tools/recolor.py FILE.svg ...` can be run standalone to recolor SVGs in place.

`dev/` holds tools for icon-coverage work (not part of the build): measure which Breeze names still fall through, rank them by use in installed KDE software, render Breeze-vs-elementary contact sheets, dry-run alias rules, and resolve names with `kiconfinder6` in a sandbox. See `dev/README.md`. Ongoing work, decisions and the method are tracked in `TODO.md`.

There is no test suite. Type checking is basedpyright (configured in `pyproject.toml`, `tools/` as the root); formatting/linting uses ruff with default settings. Verification is visual: build, install, and look at Plasma (panel, tray, Dolphin, cursors).

## Build pipeline (`tools/build.py`)

The build replaces elementary's meson build, reading upstream's `meson.build` files only as data (`meson_lists` parses `name = [ [...], ... ]` blocks):

1. Copy context folders (`actions`, `apps`, ...) preserving relative symlinks.
2. Composite mimetype glyphs onto their base documents (`mime_types` in `mimes/meson.build`; port of upstream's `composite-svg.py`). Namespace prefixes are kept deliberately because QtSvg matches attributes by qualified name.
3. Create symlinks from the `links` / `mime_links` lists.
4. `recolor.py`: convert GTK's `fill='url(#gpa:foreground) #555761'` convention to KDE's `<style id="current-color-scheme">` + `.ColorScheme-*` classes with `currentColor`. `LITERAL_TO_CLASS` handles hard-coded colors in specific icons.
5. `derived.py`: generate icons elementary lacks from its own art (Wi-Fi levels with lock/limited badges, mobile data, flight mode, Bluetooth tethering, brightness, smaller tray variants, folder-<color> recolored from elementary's tan folder with the elementary palette).
6. `aliases.py` + `kde-aliases.txt`: map Plasma/Breeze icon names onto elementary icons (details below). Writes `reports/fallbacks.txt`.
7. Write a KDE `index.theme` (non-overlapping MinSize/MaxSize per size dir so KDE's 22px request doesn't get 16px art; `Inherits=breeze,hicolor`) and `@2x`/`@3x` symlinks.
8. Copy to the Mono variant and relink action icons to `-symbolic` twins (`monochrome_actions`).
   After the copy, `colortray.py` + `kde-tray-color.txt` relink Plasma's tray names in `Elementary-KDE` only (battery, Wi-Fi, wired, Bluetooth, notifications, updates, clipboard, media) to elementary's full-color art; faded/badged variants (`:dim`, `:locked`, `:limited`, `:error`, `:dot`) go to unlisted `<context>/tray/` folders. Mono keeps the monochrome tray. Names elementary draws itself at 16/24px are never replaced (GTK recolors every `-symbolic` icon, so color art under such a name becomes a flat silhouette in GTK apps). Brightness is drawn there as elementary's color monitor with its screen lit blue (darker for low) and the panel sun in pale yellow on it; the phone (KDE Connect, USB phones) gets the same lit screen (`lit_phone`). A leading `!` in a rule overrides the never-replaced policy for one name.
   Then `dark_glyph_actions` renders the color action icons with PySide6 and swaps those drawn as dark grey glyphs (window-close, text formatting, justify; invisible on dark themes) for their `-symbolic` twins, in `Elementary-KDE` only.
9. `cursors.py`: build the cursor theme, rendering Xcursor images with PySide6/QtSvg and linking to Breeze cursors for names elementary lacks.

### Icon name aliasing (`aliases.py`, `kde-aliases.txt`)

The bulk of KDE-specific behavior lives here. All alias links go into each context's `symbolic/` folder, which matches every size but is listed after the fixed-size folders, so elementary's color icons still win at 32px and up while aliases serve panel/tray sizes.

- **Rules** in `kde-aliases.txt`: `<glob over Breeze names> <elementary icon | @breeze | @keep>`, first match wins. A name is aliased only if elementary has no small icon of its own with that name.
- **Automatic**: `foo-symbolic` exists but no small `foo`, and Breeze has a small `foo`, so `foo` is linked. Mimetypes that elementary lacks fall back freedesktop-style (generic icon, then parent type, then `<media>-x-generic`) using the shared MIME database; a type's older alias names (`text-x-vcard` for `text/vcard`) get the same icon as the type.
- **Fallback policy**: KDE shortens a missing name at each `-` and takes the first hit in this theme before trying Breeze. `aliases.py` predicts that (`kde_fallback`) and forwards to Breeze when meaning would be lost (`fallback_is_wrong`, `MEANING_WORDS`, `GENERIC_ROOTS`). Review `reports/fallbacks.txt` after a build and override with rules.

## Licensing

GPL-3.0-or-later, same as upstream. `CREDITS.md` and `COPYING` are copied into every generated theme. Breeze icons are never copied into the output; they are only reached through `Inherits=` or symlinks into the installed Breeze theme.
