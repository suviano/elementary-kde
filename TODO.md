# Icon coverage: reducing what Elementary-KDE inherits from Breeze

Goal: Plasma should look consistently elementary. For every Breeze icon name
that installed KDE software uses, serve elementary art (alias, fixed fallback
or derived icon), or leave it on Breeze on purpose with a reason below.
How to work: see "Method" at the end and `dev/README.md`.

## Status

| Date | Commit | Referenced names on Breeze (22 px) | All Breeze names on Breeze |
|---|---|---|---|
| 2026-12-03 | 8408fff (start) | 624 | 5357 |
| 2026-12-04 | 23c4726 | 458 | 5031 |
| 2026-12-04 | c4da8d3 + tray round (uncommitted) | 450 | 5019 |

Baseline snapshot of 23c4726: `reports/coverage-23c4726.json` (git-ignored;
regenerate with `dev/measure.py --json` on a checkout of that commit if lost).
Per context at 23c4726, referenced names still on Breeze: Actions 285,
Applications 88, Places 17, Status 47, Emblems 9, Devices 7, Categories 2,
Emotes 2, MimeTypes 1.

## 1. Open fixes from the visual review of 23c4726 (do these first)

- [ ] **Unselected rating stars blend into dark backgrounds** (Dolphin ratings).
      `rating-unrated` → `non-starred` is elementary's dark grey color star
      (status/16). Options: `non-starred-symbolic` (follows the color scheme),
      or derive a lighter outline star. Keep `rating` and `rating-half` in the
      same style.
- [x] **Microphone in the tray is too big and only monochrome.** The tray
      item (plasma-pa) shows `microphone-sensitivity-low/medium/high` by input
      level and `-muted` when muted (checked over D-Bus while recording; the
      mic OSD uses the same names). `mic-on`/`mic-ready` are other plasma-pa
      names, not the tray item. All of them now go to 0.85 panel versions
      (`TRAY_VARIANTS`). Elementary-KDE: levels and mic-on/ready are
      elementary's color microphone, in the tray and the mic OSD (user's
      choice, 2026-12-04); muted stays the monochrome slashed mic (section 4).
- [x] **Camera indicator still shows Breeze when the camera is off.**
      `camera-off` is derived in elementary's own "off" style
      (`DISABLED_VARIANTS`: glyph at 0.5 opacity, touchpad-disabled's slash,
      gap cut around it); on/ready are the 0.85 webcam. Monochrome in both
      themes (section 4). The applet is passive when idle, so camera-off only
      shows in the tray's hidden-icons popup.
- [ ] **Gear and pin in KRunner and Kickoff are monochrome in Elementary-KDE.**
      `configure`/`settings-configure` → `preferences-system-symbolic` and
      `window-pin` → `view-pin-symbolic` are symbolic in both themes because
      elementary has no color gear or pin in `actions/`. Decide: keep (Breeze is
      monochrome there too) or give the color theme a color gear.
- [ ] **Users page icon is grey.** `preferences-system-users` → `system-users` is
      elementary's app icon, drawn as grey silhouettes. Option: `avatar-default`
      (teal), if it fits next to the other System Settings icons.

## 2. Still to verify visually (after `mise run install`)

- [ ] Kirigami inline messages (`data-error/warning/information/success`), e.g.
      in System Settings pages that show a warning banner.
- [ ] Touchpad on/off OSD (Fn key or `qdbus` toggle).
- [ ] UPS battery in the battery applet (needs a UPS).
- [ ] Keyboard layout indicator (`keyboard-layout` → `input-keyboard-symbolic`).
- [ ] More Dolphin file types that had Breeze icons (`.rar`, `.wav`, fonts, `.vcf`…).
- [ ] Dialog buttons, rest: System Settings footer (Defaults/Reset/Apply), Window
      Rules (`kcmshell6 kcm_kwinrules`), widget Configure dialog (OK/Apply/Cancel),
      Dolphin rename (F2) and "file exists" dialog.
- [ ] Security & Privacy page: only shown when a module for it is installed.
- [x] Tray round, reviewed 2026-12-04: mic tray icon (color) and mute, mic
      OSD, sleep blocked/allowed OK. Camera off shows the monochrome slashed
      webcam (as designed); disk quota shows the monochrome plain drive (as
      designed; the badged states need usage above the applet's thresholds).
- [ ] Camera indicator while a camera is in use (`camera-on`, 0.85 webcam): not
      seen yet.

Confirmed OK: weather widget; Colors/Icons/Plasma Style; Notifications, Screen
Locking, Printers, Disks, Default Applications, File Search; Dolphin folder
colors and Places; Kickoff Education; Users avatar picker unchanged.

## 3. Backlog: referenced names still on Breeze, with ideas

Counts are how many installed components reference the name (`dev/usage.py`).
Regenerate the full list with `dev/measure.py --usage reports/usage.tsv`.

**Actions (285)**
- [ ] `list-add-symbolic` (11), `list-remove-symbolic`: elementary has only color
      `list-add`/`list-remove`. Could derive a symbolic plus/minus from them.
- [ ] `edit-delete-remove(-symbolic)` (8+5): "remove from list". Candidate:
      derived symbolic minus, or `window-close-symbolic`; check meaning per use.
- [ ] `network-connect` / `network-disconnect` (5/7): no plug art. Maybe
      `network-transmit-receive`-style derive, or leave.
- [ ] `view-preview` (11), `view-list-icons/details/tree`, `view-filter`,
      `view-more-symbolic`, `application-menu`: no elementary art. Possible
      derives from elementary shapes; otherwise keep on Breeze (see decisions).
- [ ] `configure-shortcuts`, `configure-toolbars`, `bookmark-remove`,
      `transform-move/scale`, `sidebar-expand-left`, `internet-services`,
      `map-globe`, `draw-highlight`: low use, review one by one.

**Applications (88)**: mostly KDE app icons (okular, kmail, kdeconnect,
kaddressbook, kwalletmanager…); keep Breeze unless elementary has the same
meaning. System Settings leftovers: `preferences-desktop-plasma`,
`preferences-system-windows(-actions)`, `preferences-desktop-mouse` (elementary
`input-mouse` did not render cleanly at 32 px, recheck), `preferences-system-login`,
`preferences-web-browser-shortcuts`, `plasma-search`.

**Places (17)**
- [ ] Folder-with-badge names: `folder-important`, `folder-encrypted/decrypted`,
      `folder-games`, `folder-development`, `folder-mail`, `folder-print`,
      `folder-tar`, `folder-book`, `folder-bookmark`, `folder-temp`. Idea: one
      `derived.py` generator that puts an elementary emblem or glyph on the
      folder (like the Wi-Fi lock badges). Judge with `dev/sheet.py`.
- [ ] `document-multiple`, `server-database`: look for elementary equivalents.

**Status (39; 47 at 23c4726)**
- [x] `system-suspend-inhibited/uninhibited` (battery applet's panel icon when
      there is no battery, and the "sleep is blocked" line): elementary's moon
      (`weather-clear-night-symbolic`, scaled 1.15: it is drawn 11x9 px) for
      allowed, the same moon dimmed and slashed for blocked. elementary has no
      suspend art (`system-suspend-symbolic` is a Breeze link).
- [x] `disk-quota*` (diskquota applet): panel drive for normal/low (Breeze's
      orange state; elementary has no fill levels), the Wi-Fi "limited" badge cut into
      the lower right for high (yellow) and critical (red); plain `disk-quota`
      (applet icon) → color `drive-harddisk`.
- [ ] Optional: mic-on/camera-on red "recording" dot (Breeze separates recording
      from ready); `derived._with_dot` could mark the `*-on` names. Not done:
      waiting for a decision.
- [ ] `dialog-positive` → `process-completed` (missed in 23c4726).
- [ ] `osd-*` (display switching OSD): no elementary art.
- [ ] `weather-none-available`, `weather-hail`, `weather-freezing-rain`.
- [ ] `input-keyboard-battery`, `phone-battery`, `input-mouse-battery`
      (Devices too): device + battery level; derive?

**Emblems (9)**: `emblem-mounted/unmounted` (Dolphin places overlay),
`emblem-encrypted-unlocked`, `emblem-added/remove`, `emblem-pause`, `package-*`
(Get New Stuff dialogs).

**Devices (7)**: `cpu`, `auth-sim`, `input-touchscreen-symbolic`; `input-keyboard-virtual`
is an existing `@breeze` decision (elementary's `onboard` app icon might fit).

**MimeTypes (1)**: `text-wiki`. The other 125 inherited names are not in the
shared MIME database (WPS Office, app-specific types); low priority.

## 4. Decisions: left on Breeze on purpose (don't redo without a new reason)

- `arrow-*`: elementary has no chevrons, only bold `go-*` arrows, wrong on
  expanders and dropdowns.
- `application-menu`, `view-more`, `overflow-menu`: elementary's `open-menu` is a
  color gear with no symbolic version.
- `view-hidden`/`view-visible`, `password-show-*`: elementary's eyes are color-only
  icons in `status/16`, no symbolic.
- `window-minimize/maximize/restore`: fullscreen is not maximize.
- `start-here-kde*`: elementary's `start-here` is a magnifier.
- `applications-all`: no grid icon.
- `user`/`user-symbolic`: aliasing them made KDE's dash-shortening turn
  `user-busy`, `user-online`, `user-group-*` and the Users KCM avatar pictures
  into a generic avatar.
- `chronometer-*` variants: pause/start/reset would lose meaning (plain
  `chronometer` is mapped).
- `preferences-desktop-touchpad`: elementary's `input-touchpad` is a flat grey square.
- Camera indicator in color: elementary's color `camera-web` is a lens that
  does not read as a webcam at 22 px; the camera stays monochrome in both themes.
- Muted microphone in color: a dimmed color mic would lose elementary's slash;
  it stays the monochrome slashed mic in Elementary-KDE (tray and mute OSD),
  while the level names are color (user's choice).
- `kdeconnect-tray(-symbolic)`: KDE Connect branding (falls under KDE app
  icons). `smartphone-symbolic` would fit the meaning; ask before changing.
- Existing `@breeze` rules: `battery-profile-*`, `redshift-status-*`,
  `input-keyboard-virtual*`, `network-vpn*`, `audio-radio*`, `update-busy*`.
- Emotes, KDE app icons without an elementary equivalent.

## Method (what worked)

1. Measure: `dev/usage.py` then `dev/measure.py --usage reports/usage.tsv
   --compare reports/coverage-<last commit>.json`.
2. Pick candidates; render `dev/sheet.py` (Breeze vs elementary, light and dark)
   and look at the PNG before writing a rule.
3. Prefer, in order: alias rule → fix wrong fallback → derive in `derived.py` →
   leave on Breeze with a reason in section 4. No freehand artwork.
4. Mono: a plain name aliased to a color icon in `actions/` must come with its
   `-symbolic` name aliased to the target's `-symbolic` twin (symbolic line
   first); then Mono and the dark-glyph swap handle it. Targets outside
   `actions/` stay color in Mono, so prefer a symbolic target there.
5. Dry-run globs (`dev/rules_dryrun.py --from '<first new pattern>'`): a short
   glob captures longer names (`view-sort*` took `view-sort-descending-name`).
6. Before building, save `reports/fallbacks.txt`; after building, diff its
   sections (`## kept:` has a colon, `## forwarded to Breeze`, `## file types`).
   A new short alias changes KDE's dash-shortening for longer names.
7. `mise run build`, check with `dev/kfind.sh` (both themes),
   `git status -- Elementary-KDE*` (deletions should be old Breeze links that
   moved), basedpyright, `ruff check tools/ dev/`. `ruff format` already fails
   on all of `tools/` at HEAD; don't reformat as part of this work.
8. Commit nothing until the user reviewed; list visual checks for them.
