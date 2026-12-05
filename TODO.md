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
| 2026-12-04 | 0da6b83 (tray round) | 450 | 5019 |
| 2026-12-04 | 0da6b83 + section 1 (uncommitted) | 450 | 5018 |
| 2026-12-04 | 0da6b83 + section 1 + backlog (uncommitted) | 428 | 4988 |
| 2026-12-04 | 246b3fa + tray applets (uncommitted) | 416 | 4966 |

Baseline snapshot of 23c4726: `reports/coverage-23c4726.json` (git-ignored;
regenerate with `dev/measure.py --json` on a checkout of that commit if lost).
Per context at 23c4726, referenced names still on Breeze: Actions 285,
Applications 88, Places 17, Status 47, Emblems 9, Devices 7, Categories 2,
Emotes 2, MimeTypes 1.

## 1. Open fixes from the visual review of 23c4726 (do these first)

- [x] **Unselected rating stars blend into dark backgrounds** (Dolphin ratings).
      `rating-unrated(-symbolic)` → `non-starred-symbolic` (outline in the text
      color); `rating` stays elementary's gold `starred`; `rating-half` is
      derived (`derived.half_star`): gold left half, outline right half, the
      way KDE's rating painter splits half stars from those two icons.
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
- [x] **Gear and pin in KRunner and Kickoff are monochrome in Elementary-KDE.**
      Kept monochrome (user's decision, 2026-12-04; see section 4).
- [x] **Users page icon is grey.** `preferences-system-users` → `avatar-default`
      (elementary's round teal user), beside the other colored System Settings
      icons.

- [x] **Tray applets looked out of place next to the color tray** (user,
      2026-12-04): Disk Quota, Input Method, Trash, Vaults, Wallet, KDE Connect,
      Lock Keys Status, Power & Battery, Printers. Names checked in each
      applet's QML (panel names often get "-symbolic" appended). Elementary-KDE
      (`kde-tray-color.txt`): disk quota → color drive,
      `:limited` badge for high and new `:error` badge for critical; vault →
      `folder:locked` / error `folder:limited`; wallet → gold padlock closed /
      open (`changes-prevent/allow`); KDE Connect → `phone`; input method →
      color `input-keyboard`; Power & Battery without a battery
      (`speedometer-symbolic`) → `preferences-system-power`. Both themes
      (`kde-aliases.txt`): lock keys `input-num-on` → `num-lock-symbolic`,
      `input-combo-on` → `caps-lock-symbolic` (were Breeze); wallet →
      `changes-prevent/allow-symbolic`; `kdeconnect-tray(-symbolic)` →
      `phone(-symbolic)`. Lock keys, Trash and Printers stay monochrome
      (section 4).
- [x] **Disk quota, trash, lock keys and printer too big in the tray** (user,
      2026-12-04): all four were drawn edge to edge (19–22 px at 22 px).
      Now 0.85 like the other panel icons: color drive via the new
      `:panel` modifier (`kde-tray-color.txt`), lock keys via derived
      `input-caps/num/combo-on` (`TRAY_VARIANTS`), trash and printer
      scaled in place (`derived.PANEL_OWN`, so GTK sidebars/dialogs get them
      0.85 too, as with the panel drives). `_scaled` now centres on the
      viewBox (printer-symbolic draws in 0..4.23 units).
- [ ] Mono: Vaults (`plasmavault*`) and Input Method still on Breeze; a
      monochrome folder + padlock badge could be derived (`derived.py`, like
      the Wi-Fi lock), which would also cover `folder-encrypted/decrypted`.
- [ ] Elementary-KDE: `speedometer-symbolic` is also a plasma-systemmonitor
      page icon, which now shows the yellow power icon there. Check it; if it
      looks wrong, Power & Battery has no other name to hook.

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
      Superseded in Elementary-KDE by the tray-applets round (color drive).
- [ ] Camera indicator while a camera is in use (`camera-on`, 0.85 webcam): not
      seen yet.
- [x] Section 1 + backlog round, reviewed 2026-12-04: add/remove buttons
      (Time Zones, Bluetooth, wallpaper), Dolphin split view / shortcuts /
      multi-file Properties, KAddressBook / KOrganizer / System Monitor widget,
      rating stars, Users icon: OK.
- [ ] Emblems: paused printer job or audio stream (`emblem-pause`), unlocked
      Plasma Vault (`emblem-encrypted-unlocked`), `emblem-added/remove`: not
      seen yet.

Confirmed OK: weather widget; Colors/Icons/Plasma Style; Notifications, Screen
Locking, Printers, Disks, Default Applications, File Search; Dolphin folder
colors and Places; Kickoff Education; Users avatar picker unchanged.

## 3. Backlog: referenced names still on Breeze, with ideas

Counts are how many installed components reference the name (`dev/usage.py`).
Regenerate the full list with `dev/measure.py --usage reports/usage.tsv`.

**Actions (275; 285 at 23c4726)**
- [x] `list-add-symbolic` → `tab-new-symbolic` (elementary's bold plus);
      `list-remove-symbolic` derived (`derived.list_remove`: the plus's
      horizontal bar). Mono's `list-add`/`list-remove` now swap to them.
- [x] `edit-delete-remove(-symbolic)`: every use is "remove this item"
      (timezone, wallpaper image, Bluetooth device, panel) → elementary's minus
      (`list-remove`, symbolic: the derived minus). Breeze draws a red cross.
- [x] `configure-shortcuts*` → `input-keyboard-symbolic`;
      `view-split-left-right*` → `view-dual-symbolic`; `internet-services*`,
      `map-globe*`, `internet-web-browser-symbolic` → elementary's line globe
      (`preferences-system-network-symbolic`).
- [x] Reviewed, left on Breeze (section 4): `network-connect/disconnect`,
      `view-preview`, `view-list-icons/details/tree`, `view-filter`,
      `sidebar-*`, `draw-highlight`, `transform-move/scale`, `bookmark-remove`.
- [ ] `configure-toolbars`: not reviewed yet.

**Applications (83; 88 at 23c4726)**: mostly KDE app icons (okular, kmail,
kdeconnect, kwalletmanager…); keep Breeze unless elementary has the same
meaning.
- [x] Same meaning, mapped like Dolphin/Kate: `kaddressbook` →
      `x-office-address-book`, `korganizer` and `office-calendar` →
      `x-office-calendar`, `ksysguardd` → `utilities-system-monitor`.
- [ ] Still open: `preferences-desktop-plasma`, `preferences-system-windows(-actions)`
      (`window-new` means "new window"; `preferences-desktop-workspaces` is virtual
      desktops), `preferences-system-login` (`system-lock-screen` is the lock
      screen, not login). `preferences-desktop-mouse`: elementary's 32 px
      `input-mouse` still overflows its canvas (rechecked 2026-12-04).

**Places (15; 17 at 23c4726)**
- [ ] Folder-with-badge names: `folder-important`, `folder-encrypted/decrypted`,
      `folder-games`, `folder-development`, `folder-mail`, `folder-print`,
      `folder-tar`, `folder-book`, `folder-bookmark`, `folder-temp`. Idea: one
      `derived.py` generator that puts an elementary emblem or glyph on the
      folder (like the Wi-Fi lock badges). Judge with `dev/sheet.py`.
- [x] `document-multiple(-symbolic)` → `edit-copy(-symbolic)` (two pages);
      `server-database` → `office-database`.

**Status (38; 47 at 23c4726)**
- [x] `system-suspend-inhibited/uninhibited` (battery applet's panel icon when
      there is no battery, and the "sleep is blocked" line): elementary's moon
      (`weather-clear-night-symbolic`, scaled 1.15: it is drawn 11x9 px) for
      allowed, the same moon dimmed and slashed for blocked. elementary has no
      suspend art (`system-suspend-symbolic` is a Breeze link).
- [x] `disk-quota*` (diskquota applet): panel drive for normal/low (Breeze's
      orange state; elementary has no fill levels), the Wi-Fi "limited" badge cut into
      the lower right for high (yellow) and critical (red); plain `disk-quota`
      (applet icon) → color `drive-harddisk`. That is Mono now; Elementary-KDE's
      tray shows the color drive with badges (tray-applets round, section 1).
- [ ] Optional: mic-on/camera-on red "recording" dot (Breeze separates recording
      from ready); `derived._with_dot` could mark the `*-on` names. Not done:
      waiting for a decision.
- [x] `dialog-positive` → `process-completed` (missed in 23c4726).
- [ ] `osd-*` (display switching OSD): no elementary art.
- [ ] `weather-none-available`, `weather-hail`, `weather-freezing-rain`.
- [ ] `input-keyboard-battery`, `phone-battery`, `input-mouse-battery`
      (Devices too): device + battery level; derive?

**Emblems (5; 9 at 23c4726)**
- [x] `emblem-encrypted-unlocked` → `changes-allow-symbolic` (open padlock);
      `emblem-pause` → `media-playback-pause`; `emblem-added/remove` →
      `list-add/remove`. In Mono these follow their action targets and are
      monochrome (the links follow Mono's swapped action icons).
- [ ] `emblem-mounted/unmounted` (Dolphin places overlay): no elementary art.
      `package-*` (Get New Stuff dialogs).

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
- Gear (`configure`, `settings-configure`) and pin in Elementary-KDE: stay
  monochrome. elementary has no color pin, and its color gears are silver
  (`open-menu`) or a dark round app icon (`preferences-system`); a color gear
  would sit next to the monochrome pin in Kickoff's header.
- `network-connect`/`network-disconnect`: elementary's only connection glyph
  is the wired `<···>`, wrong on plasma-nm's Wi-Fi Connect buttons; mapping
  only "disconnect" (`network-offline`) would split the button pair.
- `view-preview`: elementary's `image-x-generic-symbolic` is a bare square frame.
  `view-list-icons/details/tree`, `view-filter`: no grid, list, tree or funnel.
- `sidebar-*`: elementary's `pane-show/hide` are a bracket with an arrow
  (reads as log in/out) and their left/right mapping to KDE's names is unclear.
- `draw-highlight`: elementary's highlighter is color-only; it would be the
  only color tool among Spectacle's monochrome annotation tools.
- `transform-move/scale`, `bookmark-remove`: no elementary art with that meaning.
- `plasma-search`, `preferences-web-browser-shortcuts` (System Settings
  Search / Web Search Keywords): elementary's color magnifier `system-search`
  exists only in `actions/`, so in Mono it is swapped to the monochrome
  `edit-find-symbolic`, out of place among the color settings icons.
- `kdeconnect`: KDE Connect's app icon stays Breeze (branding). The tray
  icon `kdeconnect-tray(-symbolic)` is now elementary's phone (user asked,
  2026-12-04).
- `input-keyboard-virtual*`: Breeze in Mono; Elementary-KDE's tray shows
  elementary's color keyboard (user asked, 2026-12-04). The "virtual" meaning
  and the show/hide arrows are lost; the applet draws its own red badge when
  the on-screen keyboard is unavailable.
- Trash and Printers in Elementary-KDE's tray: stay elementary's monochrome
  glyphs (user's choice, 2026-12-04). The applets ask for
  `user-trash(-full)-symbolic` / `printer-symbolic`, which elementary draws
  itself; color art under those names becomes a flat white silhouette in GTK
  apps (checked with GTK's symbolic loader: Nautilus sidebar, file chooser).
- Lock Keys Status: monochrome in both themes (user's choice, 2026-12-04);
  elementary has no color caps/num lock art, and tinting was declined.
- Power profiles (`battery-profile-powersave/performance(-symbolic)`, and
  plain `speedometer` for balanced: popup header, panel icon on a non-default
  profile): stay Breeze (user's choice, 2026-12-04). elementary has no
  leaf/gauge/rocket art; its battery levels read as charge, the moon already
  means sleep, gears mean "run". Only `speedometer-symbolic` (Power & Battery
  without a battery) is elementary's bolt.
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
