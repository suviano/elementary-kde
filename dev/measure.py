"""Coverage report: which Breeze icon names a built theme serves with elementary art.

    .venv/bin/python -I dev/measure.py [THEME] [--usage reports/usage.tsv] [--top 30]
                                       [--json OUT.json] [--compare OLD.json]

THEME defaults to Elementary-KDE. Buckets per requested size (16 22 24 32 48):
  a   our theme has the name in a folder whose MinSize..MaxSize covers the size,
      and the file is elementary art
  a~  our theme has the name only in folders that don't cover the size
      (KDE scales elementary art; counted as missing at that size)
  b   no exact name; KDE's dash-shortening (aliases.kde_fallback) lands on
      elementary art in our theme
  c>  Breeze art reached through a link in our theme (forwarded on purpose,
      see reports/fallbacks.txt)
  c   not in our theme at all: KDE falls through to Breeze
--usage ranks the c/c> names at 16/22 px by how many installed KDE components
reference them (dev/usage.py). --compare prints elementary vs Breeze counts at
22 px next to an earlier --json snapshot.
Validated against kiconfinder6 (see dev/README.md).
"""
import configparser
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import aliases

BREEZE = Path("/usr/share/icons/breeze")
SIZES = [16, 22, 24, 32, 48]
CTX_ORDER = ["Actions", "Applications", "Categories", "Devices", "Emblems",
             "Emotes", "MimeTypes", "Places", "Status", "Animations"]
Result = dict[str, dict[str, dict[str, str]]]  # context -> name -> size -> bucket


def read_index(theme: Path) -> dict[str, dict[str, str]]:
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str  # type: ignore[assignment]
    _ = cp.read(theme / "index.theme", encoding="utf-8")
    dirs = cp["Icon Theme"]["Directories"].split(",")
    return {d: dict(cp[d]) for d in dirs if d in cp}


def size_range(info: dict[str, str]) -> tuple[int, int]:
    size = int(info["Size"])
    kind = info.get("Type", "Threshold")
    if kind == "Fixed":
        return size, size
    if kind == "Scalable":
        return int(info.get("MinSize", size)), int(info.get("MaxSize", size))
    t = int(info.get("Threshold", 2))
    return size - t, size + t


def breeze_names() -> dict[str, set[str]]:
    by_ctx: dict[str, set[str]] = defaultdict(set)
    for d, info in read_index(BREEZE).items():
        if "@" in d:
            continue
        for f in (BREEZE / d).glob("*.svg"):
            if not f.stem.endswith("-rtl"):
                by_ctx[info.get("Context", "?")].add(f.stem)
    return by_ctx


def classify(theme: Path) -> Result:
    elem: dict[int, set[str]] = {s: set() for s in SIZES}
    fwd: dict[int, set[str]] = {s: set() for s in SIZES}
    elem_any: set[str] = set()
    fwd_any: set[str] = set()
    breeze_root = str(BREEZE.resolve())
    for d, info in read_index(theme).items():
        if "@" in d:
            continue
        lo, hi = size_range(info)
        for f in (theme / d).glob("*.svg"):
            if not f.exists():
                continue  # broken link
            is_fwd = str(f.resolve()).startswith(breeze_root)
            (fwd_any if is_fwd else elem_any).add(f.stem)
            for s in SIZES:
                if lo <= s <= hi:
                    (fwd if is_fwd else elem)[s].add(f.stem)
    present = elem_any | fwd_any
    result: Result = {}
    for ctx, names in breeze_names().items():
        for n in names:
            per: dict[str, str] = {}
            fb = None if n in present else aliases.kde_fallback(n, present)
            for s in SIZES:
                if n in elem[s]:
                    per[str(s)] = "a"
                elif n in fwd[s] or n in fwd_any:
                    per[str(s)] = "c>"
                elif n in elem_any:
                    per[str(s)] = "a~"
                elif fb is None:
                    per[str(s)] = "c"
                else:
                    per[str(s)] = "b" if fb in elem_any else "c>"
            result.setdefault(ctx, {})[n] = per
    return result


def is_breeze(bucket: str) -> bool:
    return bucket.startswith("c")


def main() -> None:
    args = sys.argv[1:]
    def opt(flag: str) -> str | None:
        return args[args.index(flag) + 1] if flag in args else None
    positional = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    theme = Path(positional[0]) if positional else REPO / "Elementary-KDE"
    top = int(opt("--top") or 30)
    res = classify(theme)

    print(f"# {theme.name}")
    print("context        total | " + " | ".join(f"{s:>2}px    a  a~    b   c>    c" for s in SIZES))
    tot: defaultdict[tuple[str, str], int] = defaultdict(int)
    for ctx in CTX_ORDER:
        names = res.get(ctx, {})
        cells = []
        for s in map(str, SIZES):
            cnt: defaultdict[str, int] = defaultdict(int)
            for per in names.values():
                cnt[per[s]] += 1
                tot[(s, per[s])] += 1
            cells.append(f"{cnt['a']:5} {cnt['a~']:3} {cnt['b']:4} {cnt['c>']:4} {cnt['c']:4}")
        print(f"{ctx:13} {len(names):6} | " + " | ".join(cells))
    cells = [f"{tot[(s, 'a')]:5} {tot[(s, 'a~')]:3} {tot[(s, 'b')]:4} {tot[(s, 'c>')]:4} {tot[(s, 'c')]:4}"
             for s in map(str, SIZES)]
    print(f"{'TOTAL':13} {sum(len(v) for v in res.values()):6} | " + " | ".join(cells))

    if out := opt("--json"):
        _ = Path(out).write_text(json.dumps(res))
    usage: dict[str, tuple[int, str]] = {}
    if u := opt("--usage"):
        for line in Path(u).read_text().splitlines():
            name, score, where = line.split("\t")
            usage[name] = (int(score), where)

    if old_file := opt("--compare"):
        old: Result = json.loads(Path(old_file).read_text())
        print(f"\n## 22 px vs {old_file}: elementary (a, a~, b) | Breeze (c>, c) | referenced Breeze")
        print("| Context | Elementary | Breeze | Referenced on Breeze |\n|---|---|---|---|")
        totals = [0] * 6
        for ctx in CTX_ORDER[:-1]:
            row = []
            for d in (old.get(ctx, {}), res.get(ctx, {})):
                row.append(sum(1 for p in d.values() if not is_breeze(p["22"])))
            for d in (old.get(ctx, {}), res.get(ctx, {})):
                row.append(sum(1 for p in d.values() if is_breeze(p["22"])))
            for d in (old.get(ctx, {}), res.get(ctx, {})):
                row.append(sum(1 for n, p in d.items() if is_breeze(p["22"]) and n in usage))
            totals = [a + b for a, b in zip(totals, row, strict=True)]
            print(f"| {ctx} | {row[0]} → {row[1]} | {row[2]} → {row[3]} | {row[4]} → {row[5]} |")
        t = totals
        print(f"| **Total** | {t[0]} → {t[1]} | {t[2]} → {t[3]} | {t[4]} → {t[5]} |")

    if usage:
        print()
        for ctx in CTX_ORDER:
            names = res.get(ctx, {})
            miss = [n for n, per in names.items() if is_breeze(per["22"]) or is_breeze(per["16"])]
            ranked = sorted((n for n in miss if n in usage), key=lambda n: (-usage[n][0], n))
            print(f"## {ctx}: {len(miss)} names on Breeze at 16/22; {len(ranked)} referenced by installed KDE software")
            for n in ranked[:top]:
                marks = "".join({"c": "x", "c>": ">", "b": "b", "a~": "~"}.get(names[n][str(s)], ".") for s in SIZES)
                print(f"  {usage[n][0]:3}  {n:45} [{marks}]  {usage[n][1]}")
            print()


main()
