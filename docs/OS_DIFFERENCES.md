# Windows (UIA) → macOS (AX): what changes in MacDMI

This is a living document. Each entry says what upstream DMI does on Windows, what MacDMI does instead, and why. Unless stated otherwise, findings were verified on macOS 27.2.1 with Pages, Numbers and Keynote 16.0 (2026-11-30).

## 1. Accessibility API

| Concern | Windows DMI (upstream) | MacDMI | Status |
|---|---|---|---|
| Library | `pywinauto` + `comtypes` UIAutomationClient | `pyobjc` `ApplicationServices` (`AXUIElement*`) | done (`ax/element.py`) |
| Permission | none needed | The process's host app needs TCC **Accessibility**, **Screen Recording** (screenshots) and **Automation** (AppleScript fixtures and checkers) | required |
| Control type | UIA `ControlType` (41 types) | `AXRole` (the `AX` prefix dropped, e.g. `Button`) | done |
| Interaction model | 34 control patterns | AX actions (`AXPress`, `AXShowMenu`, `AXPick`, …), settable attributes (`AXValue`, `AXSelected`, `AXSelectedTextRange`), parameterized attributes (`AXRangeForLine`) | mapping in §4 |
| Element equality | `IUIAutomationElement.Compare` | `CFEqual` on `AXUIElementRef` | done |
| Failing reads | UIA raises `COMError` | About 0.1% of reads return `kAXErrorFailure` (-25200): `AXSubrole` on some buttons and menu buttons, `AXTitle` on a few menu items, and action names on splitters and links (7–10 elements per app). **User decision (2026-11-30): record, don't crash.** A read made with an `errors` dict records the failure there and returns "absent". Each node keeps its `ax_errors`, and crawls count them (`controls_with_ax_errors`). Every other AX error still raises. | done |

## 2. Identifiers and descriptions

- **Control identifier** (paper §4.1, upstream `get_control_identifier`): `primary|control_type|ancestors`, with the 3 nearest ancestors joined by `/`. Primary is `(AXIdentifier)` if present, else the name, else `[NoText]`. 80–94% of iWork controls carry an `AXIdentifier` (906/1024 in Pages, 802/974 in Numbers, 752/800 in Keynote).
- **Selector identifiers (macOS only).** Many menu items expose their *action selector* as `AXIdentifier` (e.g. `fieldTypeSelectedWithMenuItem:`). It is shared by up to 16 items. An identifier ending in `:` is therefore not used, and the name takes its place. Without this rule, 845 controls collapsed into far fewer ids. With it, 832 of 845 are unique; the rest are true duplicates in Pages' menus.
- **Content-derived names (macOS only).** Pages' `AXPage` has the description "page 1, summary: <first words of the document>". As an ancestor it would make ids depend on the document's text. Content containers (`AXPage`, `AXLayoutItem`, `AXCell`, `AXRow`, `AXStaticText`, `AXImage`) therefore contribute `[AXRole]` instead of their name.
- **Not controls:** menu separators (unnamed `AXMenuItem`), window chrome (close/minimize/zoom/full-screen) and scroll-bar parts (`AXIncrementArrow`, `AXDecrementPage`, …). The scroll-bar parts alone made 33 duplicate ids.
- **Name.** `AXTitle`, else `AXDescription` (iWork toolbar and inspector buttons are often description-only), else the value for static text and cells.
- **Description** (the serializer's `desc`): `AXHelp` (the tooltip), else `AXDescription` when it differs from the name. iWork sets `AXHelp` on only 0–37 elements per app.

## 3. Windows, menus, dialogs

- **Surfaces instead of z-order.** Upstream ranks top-level windows with `win32gui`. MacDMI walks the whole app from the application element and tags each control with its surface: `menubar`, `menu`, `popover`, `sheet` or `window`. The topmost operable surface (paper §4.3) is then open menu > popover > sheet > focused window. The menu bar is always reachable. Snapshotting from the app root also keeps ids identical between the crawler and the executor.
- **Menus.** Windows Office is ribbon-only. On macOS, **closed menus are enumerable**: menu items are AX children even while the menu is closed. The crawler therefore reads the whole menu tree without clicking. At run time a submenu is "on screen" only while its parent's `AXSelected` is true. Pressing a menu-bar item opens it, and Escape closes one level.
- **Dialogs.** iWork's Settings, Fonts and similar panels are windows, and its confirmations are sheets (`AXSheet`). Closing priority follows the paper (OK > Done > Close > Cancel). The executor never closes the document window (`AXMain`).
- **New-window detection.** Upstream uses a COM window-opened event. **MacDMI does not use an `AXObserver`:** the crawler diffs full snapshots before and after each click, which also catches sheets, popovers and inspector panes that are not windows. This is a deliberate simplification of the plan.
- **App activation (macOS only).** `NSRunningApplication.activateWithOptions_` is ignored from a background process on recent macOS. `App.activate` uses an AppleScript `activate`, which is honoured. **`NSWorkspace.frontmostApplication` is cached and goes stale in a process without a run loop**: it reported Pages as frontmost after Pages had quit. Front-most is therefore read from `CGWindowListCopyWindowInfo` (the owner of the first on-screen layer-0 window).
- **Launching (macOS only).** Launched without a document, iWork shows the Open panel. That panel runs in a separate system process and takes the front. A just-launched app also rejects `make new document` (-2710) for a few seconds. `env.fresh` therefore starts the app through AppleScript `launch`, waits until scripting answers, closes restored windows, builds the fixture document, and keeps it open.
- **Fixture documents must not live in iCloud Drive.** The repo is in iCloud Drive. Each reset deletes the fixture package, saves it again, and reopens it. When those fixtures were saved inside the repo, iWork often showed "*X* can't be opened right now. The file format is invalid." The likely cause is that iCloud was still syncing the package. The alert is app-modal, and it blocks AppleScript until the 120 s timeout, which caused the first crawl's reset failures. Fixtures now live in `~/Library/Caches/macdmi/fixtures` (`env.FIXTURES`). The document that `build_fixture` leaves open is also no longer opened a second time.
- **Insert buttons switch the inspector (iWork).** The toolbar's Text, Comment and Pivot Table buttons insert a new object and select it. The Format inspector then shows that object's tabs. The differential crawl recorded those tabs as children of the insert button, so Text-inspector controls had a path through `Text(Button)`, and visiting them inserted a text box (found in sweep `numbers_ms1`). These buttons are now leaves (`inserters` in `configs/apps/common.yaml`), like the insert galleries' thumbnails. Office's ribbon has the same insert-then-select behaviour, but the paper does not describe a rule for it.
- **Stale running-application list (macOS only).** `NSRunningApplication.runningApplicationsWithBundleIdentifier_` is refreshed by run-loop notifications; in this run-loop-less harness it reported a just-relaunched Pages as not running after many quit/relaunch cycles. `ax.element.running` pumps the run loop for 50 ms before each lookup.
- **Window titles** include the file extension (`fx.pages`).
- **Keynote** reopens on the last-viewed slide, and AppleScript cannot set the current slide.

## 4. Interactions (state / observation declarations)

| Interface | UIA pattern (upstream) | AX mechanism | Status |
|---|---|---|---|
| `set_scrollbar_pos` | ScrollPattern | settable `AXValue` (0–1) of the scroll area's `AXVerticalScrollBar` / `AXHorizontalScrollBar` | verified (Pages) |
| `select_lines` | TextPattern line unit | `AXRangeForLine` → set `AXSelectedTextRange` (`AXValueCreate(kAXValueCFRangeType, …)`) | verified (Pages body) |
| `select_paragraphs` | TextPattern paragraph unit | **No AX paragraph unit.** Paragraphs are the non-empty runs of `AXValue` split on line breaks (iWork uses `\r`), then `AXSelectedTextRange` is set. Upstream also skips empty paragraphs (`non_empty=True`). Resolves open decision 7. | verified (Pages body) |
| `select_controls` | SelectionItemPattern | `AXSelected = true` (iWork canvas objects are `AXLayoutItem`s with a settable `AXSelected`) | verified (Keynote/Numbers shapes) |
| `get_texts` | Text & Value patterns | `AXValue` / `AXTitle` / `AXDescription`, plus descendants for containers. Passive mode reads `AXTextArea` and `AXCell` values. | verified (Pages) |
| `set_toggle_state` | TogglePattern | read `AXValue` 0/1, `AXPress` if different, read back | verified |
| `set_texts` | ValuePattern | settable `AXValue`, read back. Pages' header text areas accept the write but keep the old value, so the result is VERIFY_FAILED. **Keynote's inspector fields (Opacity) accept the write and read it back, but the document is not changed** (final round, `keynote_ms_numbers` S3 ×2: field 50%, shape stayed at 100%); the field applies its value only when the edit is committed (Return/focus loss, as GUI typing does, §5). Open: commit after the write and verify a document-level property. | verified (control only) |

Each interface checks its AX capability first and returns `UNSUPPORTED` without acting when the capability is missing. The paper requires conservative execution.

## 4b. The agent's observation (UFO2 baseline, shared by S1, S2 and S3)

Aligned with upstream UFO2 as configured in the DMI repo (`ufo/config/config_dev.yaml`, `ufo/agents/processors/app_agent_processor.py`), with these macOS adaptations:
- **What gets a label.** UFO2 labels the types in its `CONTROL_LIST` (Button, Edit, TabItem, Document, ListItem, MenuItem, ScrollBar, TreeItem, Hyperlink, ComboBox, RadioButton, DataItem, Spinner, CheckBox, Image). The AX mapping, in the agent's view only (`snapshot(observe=True)`; the crawler and executor keep the navigation-only roles):
  - `AXRow` of a list or outline → `Row` (ListItem/TreeItem), named by its longest text (font rows also hold a sample glyph "Aa");
  - `AXCell` of a spreadsheet → `Cell` (DataItem), named by address (B2), with its content as the value (Numbers puts it in the cell's AXTitle, with "Column/Row header cell" suffixes removed);
  - `AXScrollBar` → `ScrollBar`; named `AXImage` → `Image`; `AXIncrementor` = Spinner; `AXLink` = Hyperlink.
- **Values.** UFO2's `datavalue` is our `datavalue`: on/off for toggles, a percentage for scroll bars, the text or selected item otherwise. Runs of empty cells are compressed to `(address, label)` pairs, as upstream's `compress_dataitem_controls` does.
- **Previous screenshot.** UFO2's `INCLUDE_LAST_SCREENSHOT`: from the AppAgent's second call on, the previous step's clean screenshot with the controls it acted on boxed, sent before the current image. Each image is preceded by a caption text part.
- **Colours.** UFO2's `ANNOTATION_COLORS` per control type on the label tags; red boxes.
- **Only visible controls get a label (macOS-specific).** A control is labelled only if its centre lies inside every enclosing scroll area, its surface and the screen. Long macOS menus and lists keep off-screen items in the AX tree with real off-screen frames; a click on one would miss. The agent scrolls (`wheel_mouse_input` over a labelled list or scroll bar), or types to select in an open menu.
- **The screenshot is a screen region (macOS-specific).** It covers the focused window plus any open menu, popover or sheet that hangs past it (`screencapture -R`), like UFO2's capture of its window rectangle. A per-window capture (`screencapture -l`) does not line up with AX frames when a popup menu extends past the document window: boxes were shifted by about a row and to the right. `click_on_coordinates` fractions refer to this region.
- **HostAgent image.** UFO2 gives the HostAgent a desktop screenshot; ours is the same region capture of the app. There is one app per task, so the rest of the desktop would add only noise.

## 4c. AppAgent prompt: in-context examples and visit rules (port gap, found 2026-12-02)

- **Prompt v1 (sweep `main1`) left out two parts of upstream's AppAgent prompt.** This is a gap in the port, not an OS difference, and it was not recorded before:
  - the in-context examples (`ufo/prompts/examples/visual/app_agent_example_as.yaml`, 10 examples, given to every setting). They teach several targets in one `visit`, "no need to output a series of navigation operations", and "select with the GUI first, then visit";
  - most of the per-app `visit` rules (`ufo/prompts/apps/*/api.yaml`, rules 0–12). v1's `DMI_APIS` keeps the format but not the rules: batch independent steps in one array, prerequisites first, toggle state, modal dialogs, incomplete forest.
- **Prompt v2 (`--prompts v2`, from sweep `numbers_ms1`) restores both:**
  - `APP_EXAMPLES` is added for every setting. The 10 examples are translated to this response schema and to macOS: letter labels, our API names (`texts` → `get_texts`, `scroll_to_percent` → `set_scrollbar_pos`), `{ENTER}` → `return`, and generic apps (mail, text editor, reminders). None is an iWork app, so no task solution leaks.
  - `VISIT_RULES_UPSTREAM` is added for S3 and S4: a condensed port of rules 1–3, 6, 10–12. The Edit/Return rule is dropped because our executor presses Return after text in a field.
  - The examples that put an action and `FINISH` in one response are written as `CONTINUE` with `Plan: <FINISH>`. This harness finishes only in an action-free response after observing, which keeps the paper's 4-call one-shot count (§5.3).
- **v1 is unchanged and stays the default,** so `main1` remains reproducible (prompts sha `93037461ddd6ec6b`, tested). Runs record `prompt_version`, and `env.json` records the v2 sha.

## 5. Input

- **Keys.** Upstream uses pywinauto `type_keys` (`{VK_CONTROL}` syntax). MacDMI posts Quartz `CGEvent`s to the app's pid, with a `cmd+shift+n` grammar (Cmd where Windows uses Ctrl).
- **Clicks.** Upstream's executor uses `click_input` (a real mouse click). MacDMI's executor uses the control's AX action (`AXPress`, then `AXPick` / `AXConfirm` / `AXShowMenu`). Only a control with no action is clicked at its centre. The GUI baseline's `click_input` uses real mouse clicks, as in UFO2.
- **Text entry.** The field is focused (`AXFocused`), then Cmd+A, typing, and Return (text fields apply their value on Return). Setting `AXValue` directly is offered only as the `set_texts` interface.

## 6. Labels, topologies and tasks

- The Windows topologies can't be reused. Each Mac app build gets its own, under `topologies/<app>/<version>/`.
- The evaluation uses iWork, not Office (user decision 2026-11-30), so tasks are written for Pages, Numbers and Keynote (`tasks/iwork.yaml`). Checkers read document state through the apps' AppleScript dictionaries. Two facts mattered for task design: Numbers' default table has a bold header row *and* header column, and this Keynote theme defaults to 1024×768.
- **Context-aware exploration** (paper §4.1). iWork's Format inspector changes with the selection, like PowerPoint's Picture Format tab. Contexts are set up by AppleScript plus AX selection (`configs/apps/*.yaml`). Pages word-processing documents cannot create shapes or tables through AppleScript (-2763), so Pages has only the text context.
- **OSWorld-W adaptation (mixed set, 2026-12-01).** Office tasks start from real `.docx`/`.xlsx`/`.pptx` files and are checked against gold files; here 8 OSWorld-W instructions are kept word for word, with synthetic AppleScript starting documents and AppleScript checkers. Facts that shaped them:
  - Pages exposes no paragraph alignment, line spacing, baseline or strike-through to AppleScript; Numbers has no hidden-row flag; Keynote has no slide background. Tasks needing those were left out (no export-based checkers).
  - **Pages opens new documents in Screen View** on this Mac (`TPOpenNewBasicDocumentsInScreenView`). Screen View has no pages: Page Break and Add Page are disabled, AppleScript `pages` is empty. Word has no equivalent default. The blank-page task (W9) starts by exiting Screen View. **Since 2026-12-03 the preference is off** (final round): every Pages run starts in page view, `env.require_page_view` refuses a document with 0 pages, and W9 no longer needs its setup step. Restore with `defaults write ~/Library/Containers/com.apple.Pages/Data/Library/Preferences/com.apple.Pages TPOpenNewBasicDocumentsInScreenView -bool true`. **Restored on 2026-12-03 at 08:10** after the final round (read back 0, then 1).
  - Insert › Page Break types character id 5 into the body text; typing that character through AppleScript does not make a page.
  - Numbers can only freeze *header* columns (frozen by default), so "freeze columns A and B" means making A and B header columns.
  - Edit › Duplicate is named "Duplicate Selection" in AX (Office: "Duplicate Slide"); AppleScript `duplicate` appends the copy at the end.
  - **Recently used fonts** are listed at the top of iWork's font menus (Office has a similar list) and persist in the sandbox container (`com.apple.<App>.plist`, key `TSWPFontRecentFontNames`). Every reset deletes the key while the app is quit, so no run sees fonts applied by earlier runs; this needs Full Disk Access for the host app.
- **Calculator** (crawled for RQ1 only): no documents and no scripting dictionary, so a reset relaunches the app and selects the mode (Basic, Scientific, Programmer) through the View menu.

## 7. Not in the upstream release (reimplemented from the paper)

- The UNG crawler (§4.1), graph→forest with cost-based externalization (§3.2), core-topology pruning (§3.3), `further_query`, `get_texts`, `set_toggle_state`, the evaluation runner and checkers.

## 8. Deliberate deviations from the upstream code (not OS-driven)

These follow the "no fallbacks" rule. Each is a behaviour of the released upstream code that the paper doesn't describe.

- **Collapsed and depth-cut nodes are marked in the core topology** (`[...]`, or `,...` after the kept children). The paper says large enumerations are collapsed and that `further_query` fetches more, but not how the core shows a node with hidden children; without a mark, such a node looks like a leaf. The AppAgent prompt explains the mark.
- **Checkboxes stay `visit` targets even when they have children** (`commands.TOGGLE_TYPES`). Upstream drops every non-leaf target. In iWork, turning a checkbox on can show options: Bold shows the paragraph style's "Update" button, and a Keynote effect shows its "Duration". So the crawl gives those checkboxes children, although pressing them is still the function. This one is driven by app behaviour, not by the OS; Office's ribbon checkboxes reveal nothing.

- **Path resolution** (`runtime/commands.py`, upstream `build_path_with_entry_refs`):
  - Upstream: when the `entry_ref_id` chain is invalid, it retries with prefixes dropped and finally returns the path inside the subtree only.
  - MacDMI: raises a `CommandError` that names the broken link.
- **Command parsing** (upstream `parse_json_format`, `filter_leaf_nodes_only`):
  - Upstream: skips invalid items, accepts a legacy `"12_(text)"` string format, and keeps a command whose id can't be decoded.
  - MacDMI: any invalid command, or an unknown id, rejects the whole `visit` call. Upstream's executor already aborted on parse errors, so the end behaviour matches.
- **Clone naming** (`model/forest.py`):
  - A node that appears more than once is named `<id>_copyN`, as upstream does.
  - The executor uses `original_node_id` rather than removing suffixes from strings.
- **Edit-type check:** done in the executor through the control's role (`TextField`, `TextArea`, `ComboBox`, `DateField`); anything else returns `NOT_EDITABLE`.
- **Fuzzy matching** (paper §3.4): candidates must have the same control type, and the score is 0.6 × name similarity + 0.4 × ancestor overlap, with a threshold of 0.75. Names are compared, never identifiers. A differing stable `AXIdentifier` vetoes a match; without that veto, `_NS:24` vs `_NS:26` once matched the wrong checkbox.
- **`further_query`**: in the paper (§3.3) but not in the released code. MacDMI renders the full subtree under each requested id, with ids shared with the core topology, or the whole forest for `-1`.

**Verified equivalence with upstream.** On upstream's Windows Excel, Word and PowerPoint forests (copied from the upstream repository by `scripts/extract_upstream_topologies.py`):
- `serialize` and `entry_ref_data` produce byte-identical output to upstream's `export_compact_paths` and `build_entry_ref_data`;
- the id map matches upstream's;
- every node resolves to a path;
- rebuilding each forest from its graph at any threshold keeps exactly the same set of click paths.

The last three run as `pytest -m upstream` (15 passed on 2026-11-30).

## Open decisions

1. Licence for the repo. **Open.**
2. Screenshots in the S1 GUI-only baseline: **yes**, an annotated screenshot plus the labelled AX control list, as in UFO2 (user, 2026-11-30).
3. Externalization threshold and core depth: **set to threshold 50, core depth 6** (the paper says "e.g. six levels") in `configs/apps/common.yaml`. Revisit once the crawled core sizes are known.
4. Models: **`openai/gpt-6.1-terra` (medium) and `openai/gpt-6-luna` (medium) via OpenRouter**, with Terra at effort none optional (user, 2026-11-30).
5. OSWorld-W download: **not needed.** The evaluation uses iWork tasks (user, 2026-11-30).
6. API budget: **$30 hard limit** (user, 2026-11-30).
7. `select_paragraph`: **implemented** as described in §4.
8. Serializer settings: **set** in `configs/apps/common.yaml`:
   - markers `TextField/TextArea/ComboBox → Edit`, `CheckBox`, `RadioButton`;
   - container types `MenuBarItem, MenuItem, MenuButton, PopUpButton, RadioButton, Button, Tab, Group`;
   - description length 30;
   - no whitelist.
9. Collapse lists: **set** per app (font and style lists) in `configs/apps/<app>.yaml`.
