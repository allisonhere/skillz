# TUI Interaction Patterns

## Navigation Contract

Make navigation predictable across the application.

Lists should generally accept arrows plus `j/k`. Spatial pane movement may use arrows plus `h/l` when it does not interfere with text editing. `Tab` and `Shift-Tab` are reliable focus-cycle fallbacks.

## Context Matters

Do not route global keys through active text inputs if those keys are valid editing characters. In forms, prioritize text editing and use explicit escape/back behavior.

When the cursor is at a boundary, spatial navigation can be useful if it is documented and predictable—for example, left at the beginning of a field returning focus to a preceding pane.

## Command Palette

Use a command palette when commands are numerous enough that permanent shortcuts become hard to discover.

Strong behavior:

- `Ctrl-K` opens when available
- typing fuzzy-filters commands
- first strong match is selected
- arrows or `j/k` navigate results
- `Enter` executes
- `Esc` closes without action
- rows show command name and shortcut when one exists
- commands may include contextual availability and disabled reasons

Prefer action names like:

- Restart container
- Open logs
- Copy address
- Change theme
- Refresh all

Avoid internal function names.

### Filtering

Subsequence (not substring) matching, scored so that word-start and prefix matches win, with stable ordering for ties:

```go
type Command struct {
    ID, Name, Shortcut string
    Enabled            bool
    DisabledReason     string
}

// scoreMatch returns (score, true) when every rune of query appears in name in
// order. Higher is better. Case-insensitive.
func scoreMatch(name, query string) (int, bool) {
    if query == "" {
        return 0, true
    }
    n, q := strings.ToLower(name), strings.ToLower(query)
    score, qi, prevMatch := 0, 0, false
    for i := 0; i < len(n) && qi < len(q); i++ {
        if n[i] != q[qi] {
            prevMatch = false
            continue
        }
        score += 1
        if i == 0 || n[i-1] == ' ' || n[i-1] == '-' {
            score += 8 // word start
        }
        if prevMatch {
            score += 4 // consecutive run
        }
        prevMatch = true
        qi++
    }
    if qi < len(q) {
        return 0, false
    }
    return score, true
}

// Filter keeps matching commands, best first, preserving input order on ties.
func Filter(cmds []Command, query string) []Command {
    type scored struct {
        cmd Command
        s   int
        i   int
    }
    var out []scored
    for i, c := range cmds {
        if s, ok := scoreMatch(c.Name, query); ok {
            out = append(out, scored{c, s, i})
        }
    }
    sort.SliceStable(out, func(a, b int) bool {
        if out[a].s != out[b].s {
            return out[a].s > out[b].s
        }
        return out[a].i < out[b].i
    })
    res := make([]Command, 0, len(out))
    for _, s := range out {
        res = append(res, s.cmd)
    }
    return res
}
```

Build the command list **from current context** each time the palette opens, so availability and disabled reasons are always true. Show disabled commands with their reason rather than hiding them — hiding teaches nothing.

## Status Hints

Show a small stable set of high-value commands on the main surface. Make hints context-sensitive in modals or special modes.

Do not duplicate the entire help screen in the footer.

## Help

`?` should open contextual help when practical. Group shortcuts by task rather than dumping one alphabetized list.

## Search and Filter

`/` is a strong search/filter convention. Make the mode obvious, provide a visible query, and make clearing/cancel behavior consistent.

For ranked search, show enough source context to explain results.

Fuzzy filters read best as: a subsequence match on the name, case-insensitive; space-separated
terms all required, in any order; ranked by score (prefix, word-start and camelCase hits and
contiguous runs up, gaps down; ties go to the shorter name) with the original sort restored when
the query clears; the parent (`..`) row pinned on top; the cursor moved to the best match on each
edit so `Enter` opens it; the matched letters bold/underlined rather than recolored (it cannot
lose contrast); a query containing glob characters stays a glob and keeps the sort order. Reject
non-matches with a cheap greedy subsequence test before running the alignment.

## Forms

Forms need explicit focus order, clear active field treatment, validation messages close to the relevant field, and safe handling of secrets.

Never reveal stored passwords/API keys merely because a field receives focus. Mask secrets by default.

## Settings Screens

- **Make Settings a destination.** Expose it in the main menu and command palette. Use a narrow category list and a detail pane with the current values and short descriptions. Mark the active category separately from keyboard focus; do not rely on color alone.
- **Collapse to one pane in narrow terminals.** `Tab` switches panes; `Enter` on a category opens its controls without changing a value. `Esc` closes the active editor, returns to the categories, then returns to the originating workspace. Preserve the selected category and row across resize and when returning from a child dialog.
- **Reuse the real editors.** Route configuration rows to existing theme pickers, connection managers, or permission dialogs. Keep their validation and confirmation behavior; a second form should not become a second way to apply the same setting.
- **Say when each choice takes effect.** Distinguish immediate changes, changes saved on exit, and options applied on restart. If the UI layers saved preferences over a config file, leave untouched defaults inherited and preserve explicit `false` separately from unset. Cancelling a preview must not persist its temporary value.
- **Two-pane category/detail modals.** `←` returns to the categories unless the cursor is editing
  text (then it moves the caret); it never changes a value. `Esc` steps back one level, and
  closes only from the categories. `→`/`Enter` on a category steps in. With no text field in the
  panel, change values with `→`/`Space` (forward) and `-` (back), since `←` is taken. Up/down wrap
  inside the focused pane.
- **Hints are one line.** Cut a long hint with an ellipsis instead of wrapping it: a wrapped hint
  makes some rows two lines and some three, and the rows below shift as you move. Write hints
  short enough that they rarely need cutting.

Verify in a real terminal: enter Settings from a populated workspace, resize with a control selected, cancel an editor, return to the workspace, and relaunch to confirm that the intended changes persisted.

## Confirmation

Confirmation dialogs should name the object and consequence:

`Delete feed “Example”? This removes its local articles.`

Prefer explicit verbs over generic `OK` where the action is consequential.

## Mouse

Mouse support is additive. Keyboard operation must remain complete.

Useful mouse behaviors:

- wheel scrolls the pane under pointer or focused pane consistently
- rows can be selected/clicked
- tabs can be clicked
- resize handles only when visually discoverable
- **A wheel tick is a button press.** Bubble Tea v1 reports it as `MouseActionPress` with
  `Button == MouseButtonWheelUp/Down`, so a handler that treats every press as a click moves the
  cursor to the row under the pointer and scrolls nothing. Switch on `Button` first: wheel scrolls
  the pane under the pointer (about 3 rows a notch, moving the cursor only when it would leave
  the window), left press/drag selects, right and middle do nothing.

Avoid hidden mouse-only capabilities.

Patterns that held up in a real client (`tidemail`):

- **Opt-in.** Capturing the mouse takes over the terminal's native click-drag text
  selection, so keep it off by default and say so in the setting's description.
- **Hit-test by recomputing the layout** the same way `View()` does (a `paneAt(x, y)`
  helper shared by click, wheel, and right-click) instead of storing rectangles. Keep that
  helper next to the layout code so they change together.
- **Wheel moves the pane under the pointer and never changes focus.** Double-click does
  exactly what `Enter` does on that row — route it through the key handler.
- **Right-click selects the row, then opens a menu of only that target's actions** (a
  folder: sync/new/rename/hide/delete; a message: reply/archive/move/delete). Build the
  items from the same command ids the palette uses so behavior cannot diverge. Do not open
  the full command palette: a flat list of everything buries the few actions that apply.
- **Context menu mechanics:** composite it at the pointer with an `overlayAt(x, y)`
  helper (a centered-modal helper is the same code with computed x/y), clamp the box inside
  the screen, skip disabled items when moving the cursor, run on click or `Enter`, and close
  on `Esc` or an outside click (swallow that click). A menu holds no state, so closing on an
  outside click is safe — do not do that to modals with unsaved edits.
- **Modals are a separate, later step.** Order: wheel scrolling in scrollable modals, then
  click-to-select in list-style modals (palette, pickers, settings sections), then
  real buttons on confirm dialogs. Leave text inputs and compose alone.
- **Clickable regions in a cell-drawn page** (an animated scene, a canvas): a layout that
  is painted cell by cell has no widget tree to hit-test, so register rectangles while
  drawing (`addHit(x, y, w, h, id)`) and have the row emitter write zero-width hit markers
  around each rectangle's cells; the compositor strips the markers and records the hit map
  once per frame. Split style runs at the rectangle's edges so a marker never lands inside
  one. Markers only exist while mouse support is on, so a page renders the same bytes
  either way.
- **Mark every row of a multi-line button on its own.** A marker left open across a newline
  records a full-width hit on each later line (it continues from column 0), so a bordered
  three-row button wrapped in one marker makes the whole row clickable. Mark line by line,
  then join.
- **A button presses on the first click.** Focus-then-activate suits fields (a toggle,
  a picker) but a labeled button is a command: one click focuses and presses it, through
  the same handler `Enter` uses.

## Quit Behavior

For applications with state that may be lost, optional quit confirmation is reasonable. For stateless tools, do not slow down quitting unnecessarily.

## Scrolling

Provide, in every scrollable pane:

- `j`/`k` and `↓`/`↑` — one row
- `Ctrl-D`/`Ctrl-U` — half page; `PgDn`/`PgUp` — full page
- `g`/`Home` — top; `G`/`End` — bottom
- keep the selected row visible with a small margin (2 rows) rather than pinning it to the edge
- show a scroll indicator when content is clipped (a rail, or `12–34/512`); a pane that silently hides content reads as a bug

A page is the focused pane's own visible height. In a stacked layout the panes differ in
height, so paging a short log by the tallest pane's height skips several screenfuls the
reader never saw.

For streaming content (logs, events, output): follow the tail while the view is at the bottom, stop following the moment the user scrolls up, resume at `G`/`End`, and show the state (`following` / `paused`).

"Stop following" means the movement still happens. Leaving follow mode is a side effect of
scrolling up, not a replacement for it, so the press that pauses the tail must also move
the selection one row. A transition that consumes its own delta — pinning the view and
cancelling the step, often an off-by-one like `n++` written to make the pin land where
you want — is the classic "this pane is lazy" complaint: the user presses `↑`, the pane
stands still, and the second press scrolls. It is not a redraw problem, and no amount of
profiling will find it.

Decide which entry is selected while paused, and keep it readable: pinning the entry that
just arrived is defensible, but pinning it to the pane's bottom edge pushes out the
entries below it — the ones that are still arriving.

Resuming by "the cursor has caught up with the newest entry" is a moving target: a feed
that keeps delivering can make the condition unreachable, and the reader presses down
forever while the pane stays paused. Give the state an explicit resume key as well, or set
a flag from a state change instead of comparing a remembered index against a growing count.

Preserve the anchor across resize: the selected row stays selected and visible; do not reset to the top.

## Terminal Key Realities

The terminal, not your app, decides what some keys mean:

- `Ctrl-I` ≡ `Tab`, `Ctrl-M` ≡ `Enter`, `Ctrl-J` ≡ `\n`, `Ctrl-H` ≡ `Backspace` on many setups — binding them as distinct actions will surprise users.
- `Ctrl-S`/`Ctrl-Q` may be swallowed by flow control; `Ctrl-C` and `Ctrl-Z` carry strong shell expectations. Do not repurpose them without an obvious, documented reason.
- A bare `Esc` is indistinguishable from the start of an Alt/escape sequence without a timeout (~25–50 ms) or the kitty keyboard protocol. Never put a destructive action on `Esc`.
- Modified keys beyond `Ctrl-<letter>` (`Ctrl-Shift-K`, `Ctrl-Enter`) are unreliable in plain terminals. Fine as an accelerator, never as the only path.
- Mouse reporting and bracketed paste change how text arrives; a "paste" is a burst of keystrokes unless bracketed paste is on — guard against interpreting pasted characters as commands.

For multi-key sequences (leader keys), show the pending prefix in the status bar and time out (~1 s) back to normal.
