# Prompt for the next session

Paste the block below into a fresh session.

---

Continue extending elementary icon coverage for Plasma in this repo.

Read first, in this order: AGENTS.md (rules: never hand-edit Elementary-KDE*/,
change tools/ and rebuild, no Breeze art copied into the output), TODO.md (status,
open fixes, backlog, decisions already made, and the method), dev/README.md
(the measurement tools).

Then:
1. Baseline: run `python3 -I dev/usage.py`, and
   `.venv/bin/python -I dev/measure.py --usage reports/usage.tsv --json reports/coverage-$(git rev-parse --short HEAD).json`.
   If reports/coverage-23c4726.json exists, also pass `--compare` with it. Copy
   reports/fallbacks.txt to reports/fallbacks-before.txt. Report the numbers briefly.
2. Work through TODO.md section 1 (open fixes from my visual review), then
   section 3 (backlog), highest-use names first. For each candidate, render a
   contact sheet with dev/sheet.py and look at it before writing a rule. Respect
   section 4: don't redo a decision without a new reason.
3. Follow the Method in TODO.md: alias → fix fallback → derive in tools/derived.py
   → leave on Breeze with a reason. Pair plain/-symbolic rules for Mono, dry-run
   globs with dev/rules_dryrun.py, diff the fallback report sections after each
   build, check both themes with dev/kfind.sh, run basedpyright and
   `ruff check tools/ dev/`.
4. Keep TODO.md current as you go: tick items, add new decisions with reasons,
   update the Status table.
5. Don't commit. When done, give me before/after counts and a list of visual
   checks (what to open, where to look) for `mise run install`.

If I give feedback as "track as TODO", only add it to TODO.md and don't change
tools/.
