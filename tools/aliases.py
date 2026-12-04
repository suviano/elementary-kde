"""Phase 3: give Plasma's panel and tray the icon names it asks for.

Two kinds of links are made, both inside each context's `symbolic` folder
(Size=16, MinSize=8, MaxSize=512). That folder matches every requested size, but
is listed after the fixed-size folders, so at 32 px and above an elementary color
icon with the same name still wins.

1. Rules from kde-aliases.txt: a name -> an elementary icon, @breeze or @keep.
2. Automatic: elementary ships "foo-symbolic" but no small "foo", and Breeze
   has a small "foo" (so Plasma asks for it by its plain name).
   File types (mimetypes): every type in the shared MIME database that
   elementary has no icon for gets elementary's icon for its family, the way
   the freedesktop spec falls back: the type's generic icon (text-x-script,
   x-office-document...), then a parent type's icon, then <media>-x-generic.
   Without this, Dolphin shows Breeze's specific icon for most formats.
3. Fallback policy: when a Breeze name is missing here, KDE shortens it at each
   "-" and takes the first elementary icon it finds (see kde_fallback). That
   is kept when it is a close variant (go-next-view -> go-next) and replaced by
   Breeze's icon when the meaning is lost (see fallback_is_wrong).
"""
import fnmatch
from collections import defaultdict
from collections.abc import Container, Iterable
from pathlib import Path

Rule = tuple[str, str]  # (name pattern, elementary icon | @breeze | @keep)
Report = dict[str, list[str]]

# Breeze context folder -> elementary context folder
CONTEXT_MAP = {
    "actions": "actions", "apps": "apps", "categories": "categories",
    "devices": "devices", "emblems": "emblems", "mimetypes": "mimes",
    "places": "places", "status": "status", "preferences": "categories",
    "applets": "status",
}
# Breeze sizes to link to, best first: 22 is what the tray and panel use.
BREEZE_SIZE_PREF = ["22", "16", "24", "32", "48", "64", "symbolic", "12", "96", "128", "256"]
SMALL = {"16", "24", "symbolic"}

# Mimetype-like names that KDE finally tries as "<major>-x-generic".
GENERIC_MAJORS = {"application", "audio", "video", "text", "image"}
# Fallback targets too generic to stand in for a more specific icon.
GENERIC_ROOTS = {"preferences-desktop", "preferences-system", "preferences-other",
                 "applications-other", "start-here", "edit", "document"}
# Name parts whose loss changes the meaning (state, security, or action).
MEANING_WORDS = {
    "on", "off", "battery", "inhibited", "uninhibited", "update", "locked",
    "unlocked", "disabled", "error", "warning", "missing", "muted",
    "encrypt", "encrypted", "decrypt", "sign", "verify", "close", "remote",
    "share", "duplicate", "replace", "swap", "delete", "remove", "add",
}
MIME_DIR = Path("/usr/share/mime")
AUTO_CONTEXTS = {"actions", "status", "devices", "places", "emblems", "categories", "preferences",
                 "applets"}  # applets: the weather icons


def read_rules(path: Path) -> list[Rule]:
    rules: list[Rule] = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].split()
        if not line:
            continue
        if len(line) != 2:
            raise ValueError(f"{path}: bad line: {raw!r}")
        rules.append((line[0], line[1]))
    return rules


def index_breeze(breeze: Path) -> dict[str, tuple[str, Path]]:
    """name -> (context, absolute file), choosing the preferred size."""
    found: dict[str, tuple[int, str, Path]] = {}
    rank = {s: i for i, s in enumerate(BREEZE_SIZE_PREF)}
    for ctx_dir in sorted(p for p in breeze.iterdir() if p.is_dir() and p.name in CONTEXT_MAP):
        for size_dir in ctx_dir.iterdir():
            if "@" in size_dir.name or not size_dir.is_dir():
                continue
            r = rank.get(size_dir.name, len(rank))
            for f in size_dir.glob("*.svg"):
                name = f.stem
                if name not in found or r < found[name][0]:
                    found[name] = (r, ctx_dir.name, f.resolve())
    return {n: (ctx, path) for n, (_, ctx, path) in found.items()}


def index_theme(out: Path, contexts: Iterable[str]) -> defaultdict[str, set[tuple[str, str]]]:
    """name -> set of (context, size-folder) present in the built theme."""
    where: defaultdict[str, set[tuple[str, str]]] = defaultdict(set)
    for ctx in contexts:
        for size_dir in (out / ctx).iterdir():
            for f in size_dir.glob("*.svg"):
                where[f.stem].add((ctx, size_dir.name))
    return where


def kde_fallback(name: str, present: Container[str]) -> str | None:
    """The icon KDE picks inside this theme for a missing `name`, or None.
    Checked against kiconfinder6 on every Breeze name (Plasma 6.8)."""
    sym = name.endswith("-symbolic")
    base = name[: -len("-symbolic")] if sym else name
    parts = base.split("-")
    seq: list[str] = []
    for i in range(len(parts), 0, -1):  # at each level: "-symbolic" first, then plain
        stem = "-".join(parts[:i])
        seq += [stem + "-symbolic", stem] if sym else [stem]
    seq = [c for c in seq if c != name]
    if parts[0] in GENERIC_MAJORS:
        seq.append(parts[0] + "-x-generic")
    return next((c for c in seq if c in present), None)


def fallback_is_wrong(name: str, found: str) -> bool:
    """True when showing `found` for `name` would mislead."""
    want, got = name.removesuffix("-symbolic"), found.removesuffix("-symbolic")
    if name.endswith("-symbolic") and not found.endswith("-symbolic"):
        return True  # asked for monochrome, would get color art
    if not want.startswith(got + "-"):
        return True  # generic mimetype fallback, unrelated icon
    if "-" not in got or got in GENERIC_ROOTS:
        return True  # too generic
    return bool(set(want[len(got) + 1:].split("-")) & MEANING_WORDS)


def _link(path: Path, target: str | Path) -> bool:
    if path.exists() or path.is_symlink():
        return False
    path.symlink_to(target)
    return True


def file_type_icons(mime_dir: Path, present: Container[str]) -> dict[str, str]:
    """icon name -> elementary icon for each MIME type whose own icon is not in
    `present`: an icon under one of the type's alias names (text-directory for
    text/vcard), then the generic icon, parent types, then <media>-x-generic.
    The alias names themselves (text-x-vcard) get the type's icon as well."""
    def table(name: str) -> list[str]:
        f = mime_dir / name
        return f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    icons = {k: v for k, v in (line.split(":", 1) for line in table("icons") if ":" in line)}
    generic = {k: v for k, v in (line.split(":", 1) for line in table("generic-icons") if ":" in line)}
    aliases: defaultdict[str, list[str]] = defaultdict(list)  # canonical type -> its older/alternative names
    for line in table("aliases"):
        alias, canonical = line.split()
        aliases[canonical].append(alias)
    parents: defaultdict[str, list[str]] = defaultdict(list)
    for line in table("subclasses"):
        child, parent = line.split()
        parents[child].append(parent)
    def icon(mime: str) -> str:
        return icons.get(mime, mime.replace("/", "-"))

    result: dict[str, str] = {}
    for mime in " ".join(table("types")).split():
        name = icon(mime)
        # the type's older names (text/x-vcard for text/vcard, audio/x-wav...)
        # are icon names too, used by Breeze and older software: same icon
        olds = [o for o in (icon(a) for a in sorted(aliases.get(mime, []))) if o not in present]
        if name in present:
            for old in olds:
                _ = result.setdefault(old, name)
            continue
        ancestry: list[str] = []
        queue = [mime]  # the type, then its parents breadth first
        while queue:
            cur = queue.pop(0)
            if cur not in ancestry:
                ancestry.append(cur)
                queue += parents.get(cur, [])
        candidates: list[str | None] = [icon(a) for a in sorted(aliases.get(mime, []))] + [generic.get(mime)]
        for cur in ancestry[1:]:
            candidates += [icon(cur), generic.get(cur)]
        candidates.append(mime.split("/")[0] + "-x-generic")
        target = next((c for c in candidates if c is not None and c in present), None)
        if target:
            result[name] = target
            for old in olds:
                _ = result.setdefault(old, target)
            if name.lower() not in present:  # Breeze also ships all-lowercase
                _ = result.setdefault(name.lower(), target)  # copies (…macroenabled.12)
    return result


def apply(out: Path, contexts: list[str], rules: list[Rule], breeze: Path,
          mime_dir: Path = MIME_DIR) -> tuple[dict[str, int], Report]:
    if not breeze.is_dir():
        print(f"  warning: {breeze} not found; skipping Plasma name aliases")
        return {}, {"kept": [], "forwarded": [], "file_types": []}
    bz = index_breeze(breeze)
    theme = index_theme(out, contexts)
    own = set(theme)  # elementary's icons and its own links, before any alias
    stats: defaultdict[str, int] = defaultdict(int)
    missing_targets: set[str] = set()

    def has_small(name: str) -> bool:
        return any(size in SMALL for _, size in theme.get(name, ()))

    def alias(name: str, target: str) -> None:
        locs = theme.get(target)
        if not locs:
            missing_targets.add(target)
            return
        sym = [ctx for ctx, size in locs if size == "symbolic"]
        if sym:
            dirs = [(sym[0], "symbolic")]
        else:
            dirs = sorted(locs)
        made = False
        for ctx, size in dirs:
            if _link(out / ctx / size / f"{name}.svg", f"{target}.svg"):
                theme[name].add((ctx, size))
                made = True
        stats["mapped to elementary"] += made

    def to_breeze(name: str) -> None:
        ctx, path = bz[name]
        ectx = CONTEXT_MAP[ctx]
        if _link(out / ectx / "symbolic" / f"{name}.svg", path):
            theme[name].add((ectx, "symbolic"))
            stats["forwarded to Breeze"] += 1

    # 1. explicit rules, first match wins
    names = sorted(set(bz) | {p for p, _ in rules if not any(c in p for c in "*?[")})
    ruled: set[str] = set()
    for name in names:
        if name.endswith("-rtl"):
            continue
        for pattern, target in rules:
            if fnmatch.fnmatchcase(name, pattern):
                ruled.add(name)
                if target == "@keep":
                    pass
                elif target == "@breeze":
                    if name in bz and name not in theme:
                        to_breeze(name)
                elif not has_small(name) and name != target:
                    alias(name, target)
                break

    # 1b. file types: elementary's icon for the type's family
    file_types: list[str] = []
    for name, target in sorted(file_type_icons(mime_dir, own).items()):
        if name not in ruled and name not in theme:
            before = stats["mapped to elementary"]
            alias(name, target)
            file_types.append(f"{name}\t{target}")
            stats["file types"] += stats["mapped to elementary"] - before
            stats["mapped to elementary"] = before

    # 2. automatic plain name -> elementary's -symbolic icon
    for name in sorted(theme):
        if not name.endswith("-symbolic"):
            continue
        plain = name[: -len("-symbolic")]
        if plain in bz and bz[plain][0] in AUTO_CONTEXTS and not has_small(plain):
            before = stats["mapped to elementary"]
            alias(plain, name)
            stats["automatic plain names"] += stats["mapped to elementary"] - before
            stats["mapped to elementary"] = before

    # 3. fallback policy for every other Breeze name missing here
    kept: list[str] = []
    forwarded: list[str] = []
    # shortest names first, so each one sees its prefixes' final state
    for name in sorted(bz, key=lambda n: (n.count("-"), n)):
        if name in theme or name in ruled or name.endswith("-rtl"):
            continue
        found = kde_fallback(name, theme)
        if found is None:
            continue  # KDE goes on to Breeze by itself
        if fallback_is_wrong(name, found):
            to_breeze(name)
            forwarded.append(f"{name}\t{found}")
        else:
            kept.append(f"{name}\t{found}")
    stats["close variants kept"] = len(kept)
    kept.sort(); forwarded.sort()

    for t in sorted(missing_targets):
        print(f"  warning: alias target {t!r} does not exist in the theme")
    return dict(stats), {"kept": kept, "forwarded": forwarded, "file_types": file_types}
