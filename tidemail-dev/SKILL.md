---
name: tidemail-dev
description: "Use when changing the TideMail app itself (not its plugins) — repo rules, the docs-sync checklist and wiki, sandbox and pty verification, and the design decisions behind filters, retention (move-only), safe attachment opening, the Support/About scenes, and the settings and overlay mouse system."
version: 1.0.0
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [tidemail, go, bubble-tea, imap, security, docs]
    category: software-development
---

# TideMail app development

Plugins and the plugin platform are in the `tidemail-plugins` skill; screenshots and
wiki pages are in `tui-docs-screenshots`. This one is the rest of the app (`~/Projects/tidemail`,
Go + Bubble Tea, module `github.com/allisonhere/tidemail`).

## Rules that bind every change

- **Never update, replace, or reinstall the user's installed `tidemail`.** They keep an
  older build to test the update flow. Build to `/tmp/tm-dev` (`go build -o /tmp/tm-dev .`).
- **Docs ship in the same change.** A user-facing behavior change touches whichever of
  these describe it: `docs/guide.md`, `README.md`, `STATUS.md`, in-app help
  (`internal/ui/help.go`), `keybindings.csv`, `CHANGELOG.md` (Unreleased). Grep all of
  them for the feature's words first; README and STATUS go stale quietly (the Support page
  was documented as "sponsor link only" in both after it gained a star button). If nothing
  needs updating, say why in the summary.
- **The wiki is a separate repo** (`allisonhere/tidemail.wiki.git`, branch `master`). Clone
  it, `git pull --rebase`, edit the matching page (`Settings.md`, ...), push. It does not
  follow the source repo.
- **American spelling**: `color`, never `colour`, in code, docs, and messages.
- No release, tag, or version bump unless asked: a `v*` tag triggers the release workflow.
- Issue replies: draft the text for the user, post (`gh issue comment N --body-file`)
  only after they approve it.

## Verifying

```bash
gofmt -l . ; go vet ./... ; golangci-lint run                 # CI's Lint job is separate and strict
go test ./internal/ui -run 'Area'                               # targeted first
go test ./...                                                   # ui suite ~110 s
```

`golangci-lint` flags what `go vet` does not (ineffectual assignments and unused helpers in
**test files** too); a push that skips it fails CI's Lint job every time, which is how eleven
runs in a row went red. `TestLargeSelectionConfirmsOnce` (`plugin_bulk_test.go`) is flaky and unrelated to most
changes; rerun before blaming your diff. Test helpers already in `internal/ui` (reuse them,
and do not redeclare `key`, `deliver`, `sendKey`, `mustJSON`): `mouseTestModel`,
`clickOverlayHit`, `settingsMouseModel`, `modelWithTwoAccounts`, `taggedInboxModel`,
`retentionModel`, `filterListModel`, `attachModel`.

For anything visual or animated, run the built binary against a sandbox, not the user's
mail: `go run ./cmd/demoseed /tmp/sb`, then `XDG_CONFIG_HOME=/tmp/sb/config
XDG_DATA_HOME=/tmp/sb/data /tmp/tm-dev`. Set `mouse_support = true` in the sandbox
`config.toml` to test clicks. Drive it with `modern-tui/scripts/pty_frames.py`; the palette
is `:` then a command name (`:support`, `:settings`) then Enter, and a fresh sandbox
opens the Accounts overlay first, so send Esc.

## The overlay hit system (mouse)

`markHit(id, text)` wraps text in zero-width markers while `hitMarking` is on
(`MouseSupport`, set inside `renderOverlay`); `extractHits` strips them and records a
per-frame hit map; `overlayHitAt` resolves a click to an id; `clickSettings` and friends
interpret the id. Rules learned the hard way:

- Mark a multi-line piece per line (`markHitLines`); a marker open across a newline is a
  full-width hit on every later row.
- Cell-drawn scenes (`sceneCanvas`, Support's café, About's ocean) register rectangles with
  `addHit`; `lines()` emits the markers.
- Buttons use `settingsHitButton` (one click focuses and presses); fields use
  `settingsHitField` (first click focuses).
- **Switching sections must return the pulse command** (`decorativePulseCmd`) from every
  path, mouse included, or About and Support never animate. Same-section re-click returns
  nil so the tick chain is not doubled.
- Animated settings sections are About (ocean scene, or the plain page on VT52) and Support
  (café scene). VT52 themes take the plain, ASCII path; test both.

## Support page

`internal/ui/support.go` holds `supportLinks` (GitHub Sponsors, and a free **Star on
GitHub** entry with `NoCopy`, `Pitch`, `Button`). Each link owns an open field and a copy
field (`supportOpenField(i)`, `supportCopyField(i)`); a `NoCopy` link has no focusable copy
field. The café scene (`settings_support_cafe.go`) lays out rows by hand; its height gates
the string lights (+8) and the Pac-Man counter (+4), so adding rows hides the mascot at
common heights. The star shares the sponsor buttons' row for that reason; measure the gates
after any change.

## Features and the decisions behind them

- **Filters** (`internal/filter`, `internal/ui/filter_*.go`, `settings_filters.go`): one
  field/action registry (`fields.go`) drives both the manual form and the AI prompt, so a
  new field is one entry. `tag` conditions re-run when plugin annotations land. Delete is
  `d d`; `filters_enabled` is the master switch.
- **Retention** (`internal/retention`, `internal/db/retention.go`, `internal/imap/retention.go`,
  `internal/ui/retention.go`): **moves only, never deletes.** A move keeps INTERNALDATE, so
  "purge Trash by age" would delete mail the moment it arrived there. Age is the IMAP
  internal date (`UID SEARCH BEFORE`), a first run shows a preview and needs `y` before it
  may run on its own, scheduled runs are capped (500; manual 5000).
- **Opening attachments** (`internal/attachopen`, `internal/ui/open_attach.go`, `Alt+O`):
  a short allowlist of safe types opens directly, everything else asks and only `y`
  confirms; PGP/S-MIME and decrypted mail are refused (a decrypted copy must never be
  written to disk); the file is staged in a `0700` dir as `0600`, opened with the system
  default (not the configured browser command), swept on start (24 h) and removed on exit.
  Treat any widening of the allowlist as a security change.
- **Archive** (`FindArchiveMailbox`, `internal/db/accounts.go`): `\Archive`, then `\All`
  (Gmail in any language), then names. Never match on English folder names first.

## Release shape

`deploy.sh` and `deploy.conf` (`RELEASE_NOTES=changelog`) drive releases; see
`tide-tui-ecosystem`. Untracked `omp.cache` files are gitignored.
