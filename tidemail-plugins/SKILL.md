---
name: tidemail-plugins
description: "Use when building or changing TideMail plugins or the plugin platform itself — manifest capabilities and permissions, ui.screen and ui.terminal, theme files and preview, the catalog and release build, the docs-drift tests, and where Pro licensing does and does not live."
version: 1.0.0
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [tidemail, plugins, go, bubble-tea, security, catalog]
    category: software-development
---

# TideMail plugins and the plugin platform

Read the repo's `AGENTS.md` first. Two rules from it bind everything below: **never
update the user's installed `tidemail` binary** (build to `/tmp/tm-dev`), and **update
docs, help text, `keybindings.csv`, CHANGELOG, README and STATUS in the same change** as
user-facing behaviour.

## The model

A plugin is an external executable plus `plugin.toml`. TideMail starts it once per
request, writes one JSON request to stdin, reads one JSON response from stdout (1 MiB
cap, env allowlist). No daemons. API stays `api = 1`; changes are additive.

- **Plugin output is untrusted.** TideMail validates and sanitises it; nothing a plugin
  returns is an instruction. Plugins provide semantics; TideMail draws everything (no ANSI,
  no layout, no colours chosen by the plugin).
- **Permissions are not an OS sandbox.** A plugin runs as the user. Every doc that
  discusses permissions or install says so.
- Plugins load only from `~/.config/tidemail/plugins/<id>/` (`$XDG_CONFIG_HOME`). There is
  no plugins-dir env var.

| Capability | What it is |
|------------|------------|
| `plugin.test` | settings test |
| `report.run` | read-only queries, then a structured view (analytics) |
| `ui.screen` | declarative lists, forms, views that TideMail draws; every call follows a key press |
| `ui.terminal` | `terminal_command` runs on the real terminal after fingerprint approval |

`default_action` is required when more than one launch capability is declared. Permissions
live in `[permissions]` (`message_metadata`, `annotations`, `message_raw`, `contacts_read`,
`theme_preview`, …); see `docs/plugins/permissions.md`.

## Where things live (tidemail repo)

`internal/plugin` (manifest, manager, process, report, view, `screen.go`, `jsoncheck.go`,
`terminal.go`), `internal/themefile` (custom theme files), `internal/plugincatalog`
(installer), `internal/ui/plugin*.go` (overlays), `docs/plugins/*` (developer docs),
`examples/plugins/{example,analytics,screen,theme-studio}`. Official catalog plugins
(analytics, pgp, smart, spam-guard, unsubscribe-plus) are in the separate
`tidemail-plugins` repo.

## Adding or changing a capability or permission: checklist

1. Manifest validation and `knownCapabilities`; the **manager enforces it** (`Manager.Call`,
   `Screen`, `TerminalCommand` check capability themselves, not only the UI).
2. **The permission checklist in `internal/ui/plugins.go` (`permissionChecklist`) must list
   every grant.** `theme_preview` was granted but invisible until a screenshot pass found it.
3. Docs drift tests fail if docs and code disagree: `internal/plugin/docs_test.go`
   (`TestDocsMethods`, `TestDocsEventsAndCapabilities`, `TestDocsViews`, `TestDocsScreens`).
   Update the `<!-- drift:… -->` blocks in `docs/plugins/*.md`, sorted as the test expects.
4. `tidemail plugin validate|test` (and `--screen-fixture`); JSON schema and examples under
   `docs/plugins/`.
5. Help text, `keybindings.csv`, CHANGELOG (Unreleased), README/STATUS, and the wiki.
6. Old binaries reject new manifests (`manifest has unknown keys: …`): test with the repo
   build, and publish a catalog entry **only after** a release that contains the feature.

## ui.screen rules

- Strict decode: unknown fields error, duplicate JSON keys error, depth ≤ 32, state is
  opaque ≤ 64 KiB and passed back verbatim; limits are constants asserted against the docs.
- Dispatch only from an explicit key press, validated against the **last accepted screen**
  (action exists, enabled, scope satisfiable). Never from rendering, focus or a response.
- Replies are matched by session and request id; a stale reply must not clear a newer
  request's running state. `Esc` while busy cancels the process group.
- Confirmations are a UX guardrail, not enforcement against a malicious executable; say so.
- Colour fields reuse the existing colour picker through a target field, not a copy.

## Themes and preview

- Custom themes: `~/.config/tidemail/themes/<stem>.toml`, id `user/<stem>`, strict
  validation in `internal/themefile` (descriptor-based, `O_NOFOLLOW`, no symlinks, ≤ 4096
  bytes, control/format characters rejected, stem `^[a-z0-9][a-z0-9-]{0,39}$`, atomic
  replace with identity check). Unix only.
- Colours reach the terminal only as `#rrggbb` (OSC sequences are validated at the sink).
- Preview is `theme_preview` permission + per-action `preview: true` + a user key press.
  **Apply is a separate host action**, confirmed, for a saved theme only, and never
  touches tag colours.
- Selection state is by theme **name**, not index; a missing saved id is kept, not replaced
  by the default, until the user picks another.

## Terminal hand-over

`tea.ExecProcess` with stdio bound directly to `os.Std*` (not the serialised pipe), no new
process group, no shell, no args. Consent is the executable's sha256 stored per plugin
(`terminal_consent`); a changed binary asks again; settings has a revoke row. A real-PTY
test (`plugin_terminal_pty_linux_test.go`) proves the terminal modes are restored.

## Catalog and release

The installer unpacks into a staging dir, makes only `command` (and a ui.terminal plugin's
`terminal_command`) executable, validates the manifest, compares it to the catalog entry,
and **never runs the plugin**. Theme Studio tarballs are built by
`scripts/build-theme-studio.sh` inside `release.yml` (separate from the app's
`SHA256SUMS`). Never push a `v*` tag unless the user asks: that triggers the release.

## Pro / licensing boundary

Commercial features are **separate private programs** (TideContacts Pro), never compiled
into TideMail, and TideMail has no licence command or setting. A licence is verified
inside the extension (offline Ed25519 token in its data dir). The community TideContacts
host defers `pro.*` entitlement to the extension that provides the capability:
`entitlement.status`, asked once at `extensions enable`, bound to the approved executable.
Licensing and AGPL boundary are under legal review: do not publish that work without the
user's say.

## Verify before pushing

CI's **Lint** job is separate and strict. Run it yourself:

```bash
go vet ./...
golangci-lint run          # errcheck, staticcheck (De Morgan, struct conversion), unused
go test ./internal/plugin ./internal/plugincatalog ./internal/cli ./examples/...
go test ./internal/ui      # ~90 s; -race on themefile, plugin, ui is much slower
go build -o /tmp/tm-dev .  # never the installed binary
```

Dead code left behind by a refactor (helpers that moved to `pluginLaunches`, unused
constants) is what CI flags; delete it. A stray `wl-copy` process after UI tests is the
clipboard tests; kill it.

## Trying a plugin

Use a sandbox profile (`go run ./cmd/demoseed DIR`, then `XDG_CONFIG_HOME`/`XDG_DATA_HOME`
into it) and install the plugin into `DIR/config/tidemail/plugins/<id>/`. For screenshots
and wiki pages see the `tui-docs-screenshots` skill.
