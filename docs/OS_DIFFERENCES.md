# Windows (UIA) → macOS (AX): what changes in MacDMI

This is a living document. Each entry says what upstream DMI does on Windows, what MacDMI does instead, and why. Entries marked **(to verify)** are expected differences that haven't yet been confirmed by probing the apps (`scripts/probe_ax.py`).

## 1. Accessibility API

| Concern | Windows DMI (upstream) | MacDMI | Status |
|---|---|---|---|
| Library | `pywinauto` + `comtypes` UIAutomationClient | `pyobjc` `ApplicationServices` (`AXUIElement*`) | done (`ax/element.py`) |
| Permission | none needed | Terminal needs TCC **Accessibility** (+ **Screen Recording** for screenshots) | required |
| Control type | UIA `ControlType` (41 types) | `AXRole` + `AXSubrole` | identifier uses role/subrole |
| Interaction model | 34 control patterns (Invoke, Text, Scroll, SelectionItem, Toggle, …) | AX actions (`AXPress`, `AXShowMenu`, `AXIncrement`, …) + settable attributes (`AXValue`, `AXSelected`, …) + parameterized attributes (`AXRangeForLine`, `AXStringForRange`) | mapping in §4 |
| Element equality | `IUIAutomationElement.Compare` → pid+handle → properties | `CFEqual` on `AXUIElementRef` | done |

## 2. Identifiers and descriptions

- **Primary id.** Upstream uses the UIA `AutomationId`, falling back to the name (`alt_id:(autoid)|Type|anc1/anc2/anc3`). MacDMI uses `AXIdentifier` in that slot. **(to verify)**: how much of Office for Mac sets `AXIdentifier`.
- **Description.** Upstream uses UIA `FullDescription`. The macOS candidates are `AXHelp` and `AXDescription`. **(to verify)**: which one Office for Mac fills in.
- **Name.** UIA `Name` maps onto `AXTitle` / `AXDescription`, and which one carries the label depends on the role. **(to verify)**

## 3. Windows, menus, dialogs

- **Z-order.** Upstream uses `win32gui.EnumWindows`, `GetWindow(GW_HWNDPREV)` and `IsWindowVisible`. MacDMI uses `CGWindowListCopyWindowInfo` (front-to-back, filtered by owner pid) plus the app's `AXWindows` / `AXFocusedWindow`.
- **App identity.** Upstream uses the exe name (`WINWORD.EXE`). MacDMI uses the bundle id (`com.microsoft.Word`).
- **Menus.** Windows Office is ribbon-only. Mac apps also have the global `AXMenuBar`, so many functions are reachable from both the ribbon and the menu bar, which gives more merge nodes in the UNG. **(to verify)**: whether closed menus expose their items.
- **Dialogs.** Windows dialogs are separate top-level windows, detected by z-order and modality. On macOS many dialogs are **sheets** (`AXSheet`, a child of the document window), not top-level windows. Modality comes from `AXModal`. The OK/Cancel buttons are exposed directly as `AXDefaultButton` / `AXCancelButton`. **(to verify)**: which ones Office for Mac uses.
- **New-window detection.** Upstream registers a COM `UIA_Window_WindowOpenedEventId` handler on a thread. MacDMI uses an `AXObserver` (`AXWindowCreated`, `AXCreated` for sheets, `AXFocusedWindowChanged`) on a CFRunLoop.

## 4. Interactions (state / observation declarations)

| Interface | UIA pattern (upstream) | AX mechanism | Status |
|---|---|---|---|
| `scroll_to_percent` | ScrollPattern `SetScrollPercent`, then RangeValue | settable `AXValue` (0–1) on `AXScrollBar` | (to verify) |
| `select_line` | TextPattern `TextUnit_Line` | `AXRangeForLine` + set `AXSelectedTextRange` | (to verify) |
| `select_paragraph` | TextPattern `TextUnit_Paragraph` | no AX paragraph unit; open decision | (to verify) |
| `select_controls` | SelectionItemPattern | `AXSelected` / `AXSelectedChildren` | (to verify) |
| `get_texts` | TextPattern, then ValuePattern | `AXValue` / `AXStringForRange` | (to verify) |
| `set_toggle_state` | TogglePattern | `AXValue` on checkbox/radio + `AXPress` | (to verify) |

## 5. Input

- **Keys.** Upstream uses pywinauto `type_keys` (`{VK_CONTROL}` syntax). MacDMI uses Quartz `CGEvent`, and the shortcut grammar uses Cmd where Windows uses Ctrl.
- **Text entry.** Upstream clicks the field, selects all through TextPattern or Ctrl+A, then types. On macOS, the settable `AXValue` on text fields is an option. **(to verify)**: whether it triggers the app's commit handlers.

## 6. Labels and topologies

- Upstream ships Chinese/English label tables (`UI_LABEL_VARIANTS`) and `{APP_NAME}` placeholders for Windows Office. MacDMI uses the English labels of Mac Office.
- The Windows topologies can't be reused. Each Mac app build gets its own, under `topologies/<app>/<version>/`.

## 7. Not in the upstream release (reimplemented from the paper)

- The UNG crawler (§4.1), graph→forest with cost-based externalization (§3.2), core-topology pruning (§3.3), `further_query`, `get_texts`, `set_toggle_state`, the OSWorld-W runner and checkers.

## 8. Deliberate deviations from the upstream code (not OS-driven)

These follow the "no fallbacks" rule. Each is a behaviour of the released upstream code that the paper doesn't describe.

- **Path resolution** (`runtime/commands.py`, upstream `build_path_with_entry_refs`):
  - Upstream: when the `entry_ref_id` chain is invalid, it retries with prefixes dropped and finally returns the path inside the subtree only.
  - MacDMI: raises a `CommandError` that names the broken link.
- **Command parsing** (upstream `parse_json_format`, `filter_leaf_nodes_only`):
  - Upstream: skips invalid items, accepts a legacy `"12_(text)"` string format, and keeps a command whose id can't be decoded.
  - MacDMI: any invalid command, or an unknown id, rejects the whole `visit` call. Upstream's executor already aborted on parse errors, so the end behaviour matches.
- **Clone naming** (`model/forest.py`):
  - A node that appears more than once is named `<id>_copyN`, as upstream does.
  - The executor uses `original_node_id` rather than removing suffixes from strings.
- **Edit-type check** (upstream `convert_llm_output_to_structured_instructions`):
  - Upstream: checks that `{"id","text"}` targets a UIA `Edit` before navigating.
  - MacDMI: checks this in the executor instead, through the AX capability (a settable `AXValue`), because which roles accept text has to come from the probe.
- **`further_query`**: in the paper (§3.3) but not in the released code. MacDMI renders the full subtree under each requested id, with ids shared with the core topology, or the whole forest for `-1`.

**Verified equivalence with upstream.** On upstream's Windows Excel, Word and PowerPoint forests:
- `serialize` and `entry_ref_data` produce byte-identical output to upstream's `export_compact_paths` and `build_entry_ref_data` (checked once by running the extracted upstream functions);
- the id map matches upstream's;
- every node resolves to a path;
- rebuilding each forest from its graph at any threshold keeps exactly the same set of click paths.

The last three run as `pytest -m upstream`.

## Open decisions (ask before setting)

1. Licence for the repo.
2. Whether the S1 GUI-only baseline includes screenshots (UFO2 `VISUAL_MODE`).
3. The externalization cost threshold and the core depth (the paper says "e.g. six levels").
4. Model IDs and reasoning efforts (GPT-5 medium/minimal, GPT-5-mini, which Claude model).
5. Approval to download the OSWorld-W tasks.
6. API budget per full sweep.
7. How to implement `select_paragraph`, since AX has no paragraph text unit.
8. Serializer settings per app:
   - which AX roles get a type marker (upstream: Edit, RadioButton, CheckBox);
   - which roles count as containers that get descriptions (upstream: ComboBox, Group, Menu, TabItem, Pane, MenuBar, ToolBar, MenuItem, Button);
   - the description length (upstream: 30 characters);
   - the description whitelist (upstream: two Chinese PowerPoint words).

   These need the probe results.
9. The core-topology collapse list per app (the paper's "large enumerations (font lists) and manually identified nodes").
