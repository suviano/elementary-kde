"""Dry run of kde-aliases.txt (or another rule file): what each rule captures.

    python3 -I dev/rules_dryrun.py [--rules tools/kde-aliases.txt] [--from PATTERN] [--names a,b,c]

For each rule (from the one whose pattern is PATTERN, default all): how many
Breeze names it is the first match for, a sample, and SHADOWED names that it
matches but an earlier rule takes (first match wins). --names prints the
first matching rule for specific names instead. Run before building: a glob
like `view-sort*` also captures view-sort-descending-name.
"""
import fnmatch
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import aliases


def main() -> None:
    args = sys.argv[1:]
    def opt(flag: str) -> str | None:
        return args[args.index(flag) + 1] if flag in args else None
    rules = aliases.read_rules(Path(opt("--rules") or REPO / "tools/kde-aliases.txt"))
    bz = aliases.index_breeze(Path("/usr/share/icons/breeze"))
    names = sorted(set(bz) | {p for p, _ in rules if not any(c in p for c in "*?[")})
    first = {}
    for n in names:
        for i, (pat, _) in enumerate(rules):
            if fnmatch.fnmatchcase(n, pat):
                first[n] = i
                break
    if wanted := opt("--names"):
        for n in wanted.split(","):
            i = first.get(n)
            print(f"{n:40} " + ("(no rule)" if i is None else f"rule #{i}: {rules[i][0]} -> {rules[i][1]}"))
        return
    start_pat = opt("--from")
    start = next((i for i, (p, _) in enumerate(rules) if p == start_pat), 0) if start_pat else 0
    for i, (pat, target) in enumerate(rules[start:], start):
        cap = [n for n in names if first.get(n) == i]
        shadow = [n for n in names if fnmatch.fnmatchcase(n, pat) and first.get(n) != i]
        line = f"{pat:42} -> {target:36} {len(cap):3} {' '.join(cap)[:100]}"
        if shadow:
            line += f"   SHADOWED: {' '.join(shadow)[:200]}"
        print(line)


main()
