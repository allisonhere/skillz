---
name: tui-docs-screenshots
description: "Use when documenting a terminal app with real screenshots (wiki, README, docs pages) — drive the app headlessly in tmux against a fictional-data sandbox, render each screen to a PNG, check it, and write detail pages whose every claim is verified against source."
version: 1.0.0
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [tui, documentation, screenshots, tmux, wiki, bubble-tea]
    category: software-development
---

# TUI documentation screenshots

Real screenshots of a running terminal app, taken without opening a window on the
user's desktop, plus the pages that use them. Proven on TideMail: 37 screenshots
and 7 wiki pages in one session.

## Rules

- **Real output only.** Every image is the app running. No mock-ups, no edited PNGs.
- **Fictional data only, in a sandbox.** Never the user's profile, mail, tokens or home
  path. Use reserved domains (`example.com/.org/.net`, `*.invalid`) and invented brand
  names; never invent a lookalike of a real company.
- **Look at every PNG** before keeping it (read the image). Check for personal paths,
  real names, half-drawn frames, truncated overlays, glitched glyphs.
- **Every claim on a page comes from source** (manifest, README, code, docs), not from
  what the screenshot seems to show. If you could not reproduce something, say so or
  leave it out.

## Pipeline

`scripts/` here is self-contained (needs `tmux`, `chromium`, python3; a Nerd Font looks
best). Copy it next to the project if it will be reused (TideMail has `scripts/term-shot/`).

```bash
scripts/run.sh shot 150x48 HOME=/tmp/sb XDG_CONFIG_HOME=/tmp/sb/config \
    XDG_DATA_HOME=/tmp/sb/data -- /tmp/myapp-dev      # detached tmux session
scripts/k.sh shot C-p                                  # send keys, waits 0.8s
scripts/k.sh shot "Plugins (exp"                       # literal text is typed
scripts/k.sh shot Enter
scripts/s.sh shot out.png --drop-banner                # screen -> 2x PNG
tmux kill-session -t shot
```

How it works: `tmux capture-pane -p -e` keeps SGR colors; `shot.py` parses them into an
HTML grid and headless chromium screenshots it. No window ever appears.

### Cropping

Full 150x48 screens waste space: crop to the dialog or pane that matters. `scripts/crop.sh
IN OUT COL ROW COLS ROWS` crops by terminal cells (a cell is 19.2x42 px at `shot.py`'s
defaults). Pick the box from a grid overlay: ffmpeg `drawgrid=w=192:h=210:x=28:y=28` plus
`drawtext` labels every 10 columns and 5 rows, then read each dialog's left, right, top and
bottom cell. Start on the border cell and end one cell past the far border (the dialog
shadow is the next cell). For a dialog that is mostly empty, crop to its top rows unless
the footer or action row is the point (action rows and key hints usually are).
Keep the originals until the crops are reviewed.

### Traps we hit

| Symptom | Cause and fix |
|---------|---------------|
| Everything grey, no colors | The agent shell exports `NO_COLOR=1` / `TERM=dumb`; `env -u NO_COLOR` was not enough. `run.sh` uses `env -i` and passes only what the app needs. |
| `chromium` exits 21 when two captures run together | Shared `--user-data-dir`. `shot.py` makes a fresh profile per capture. Keep that if you edit it. |
| Boxes (tofu) or shifted columns on symbols such as `⬤` | Add fallback fonts (Noto Sans Symbols 2); `shot.py` also wraps each non-ASCII glyph in a fixed-width `inline-block` with `vertical-align: top`, and maps U+2B24 to `●`. |
| Sticky red "keychain unavailable" row | Sandbox has no keyring. Set the app's disable switch (TideMail: `TIDEMAIL_DISABLE_KEYRING=1`) and use `--drop-banner`; never mention it. |
| Overlay not drawn yet / stale frame | Wait after keys (`k.sh` does 0.8s); take a second capture if a screen animates. |
| Plugin or panel list scrolls its own footer off | Use a taller session (`150x48`), or resize: `tmux resize-window -t S -x 150 -y 48`. |
| App shows data from the wrong profile | Check `HOME`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME` (and state/cache dirs) all point into the sandbox. |

## Sandbox data

1. Use the app's own demo seeder if it has one (TideMail: `go run ./cmd/demoseed DIR`;
   `docs/demo/README.md`). Copy the seeded dir per task: `cp -a /tmp/pd /tmp/pd-<name>`.
2. Dashboards and classifiers need volume. Insert more fictional rows directly
   (`sqlite3`) in the format the app really stores, so a plugin or feature sees the
   same input as in real use. Dates spread over weeks; threads, sent mail, replies.
3. Pick the theme once (e.g. Catppuccin Mocha) so all pages match.
4. For features needing a server (IMAP, SMTP), run a tiny local fake in `/tmp`, outside
   the repos, and point the sandbox account at it. Say on the page what was simulated.
5. Throwaway crypto keys live inside the sandbox (`GNUPGHOME=$SB/gnupg`); keep the path
   short (gpg socket limit).
6. Clean up: `tmux kill-server`, stray helpers (`pkill -x wl-copy` after clipboard tests),
   `rm -rf` sandboxes.

## Page template (GitHub wiki flavour)

`# Name` + one sentence. An at-a-glance table: id, version, type, **Reads**, **Writes**,
**Network**, **Needs**. Then `## What it does` (first screenshots), `## Install`,
`## Using it` (real keys, in a table), `## Settings` (straight from the manifest),
`## Privacy and permissions` (exactly what is declared), `## Limits` (honest), `## Source`.

- 3–6 screenshots per page, each followed by one italic caption line saying what to look at.
- Image URL on a GitHub wiki: `https://raw.githubusercontent.com/wiki/<owner>/<repo>/images/<file>.png`;
  name files `images/<topic>-<what>.png`.
- Internal links are page names without `.md`: `[Plugin permissions](Plugin-Permissions)`.
- No first-person ("I did not run…"), no marketing, no emoji. A feature you could not run is
  documented from its README/source and flagged as such.
- Say permissions are not an OS sandbox wherever install or trust is discussed.
- Add the pages to the sidebar/Home and an index page. After writing, check that every
  `images/*.png` and every `](Page)` link target exists.
- Pages that mirror repo docs (generated wiki pages) are edited to match the docs and keep
  their source footer; do not diverge.
- A wiki push is public. Pages about unreleased features wait for the release unless the
  user says otherwise.

## Delegating pages

The pipeline is shared, so pages parallelise. Spawn one worker per 1–2 pages with: the
rules above, the tool paths, "copy the seeded sandbox first, never touch the original or
the real profile", a unique tmux session name, file ownership (only their own pages and
images; you own index, sidebar, Home), and "do not commit". Ask for: files written,
what could not be reproduced, bugs found. Then review their output yourself: view
images, grep pages for first-person text, spot-check claims.

## Screenshots are a test pass

Driving every screen finds product bugs. Fix them with a failing test first. Found in the
TideMail run: a granted permission missing from the permission checklist; a hint line that
only appeared after the second render (state set after render); a colour fallback defined
but unreachable because its key was not in the known list; a doc/README colour claim that
did not match the app. Record such mismatches in the report; do not paper over them on
the page.
