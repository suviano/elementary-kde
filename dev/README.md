# dev/: tools for icon-coverage work

Not part of the build: nothing in `tools/` imports these. They read the built
themes, the installed Breeze theme and installed KDE software. Outputs go to
`reports/` (git-ignored). Work tracking lives in `TODO.md`.

| Script | What it does |
|---|---|
| `usage.py` | Scans installed KDE software for referenced Breeze icon names → `reports/usage.tsv` (name, number of components, where). Run once per session; ~10 s. |
| `measure.py` | Per Breeze context and size (16/22/24/32/48): how many names the theme serves with elementary art (a, a~, b) vs Breeze (c>, c). `--usage` ranks what's still on Breeze; `--json` snapshots; `--compare` shows before → after at 22 px. |
| `sheet.py` | PNG contact sheet: Breeze icon vs candidate elementary target, light and dark. Use before writing a rule; look at the PNG. |
| `rules_dryrun.py` | What each rule in `kde-aliases.txt` captures (first match wins) and what earlier rules shadow. `--names a,b` shows the rule for given names. |
| `kfind.sh` | Resolves names with KDE's own `kiconfinder6` against a repo-built theme in a throwaway sandbox (doesn't touch your KDE config or cache). |

Typical loop:

```sh
python3 -I dev/usage.py
.venv/bin/python -I dev/measure.py --json reports/coverage-before.json --usage reports/usage.tsv
cp reports/fallbacks.txt reports/fallbacks-before.txt
# edit tools/kde-aliases.txt or tools/derived.py
python3 -I dev/rules_dryrun.py --from '<first new pattern>'
mise run build
.venv/bin/python -I dev/measure.py --usage reports/usage.tsv --compare reports/coverage-before.json
dev/kfind.sh Elementary-KDE-Mono some-name other-name
```

`measure.py` and `sheet.py` need the project venv (they import `tools/aliases.py`
or PySide6); `usage.py` and `rules_dryrun.py` run on system Python.
