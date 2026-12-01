"""Prompts for the UFO2-style HostAgent and AppAgent, adapted from upstream DMI
(ufo/prompts/share/base/{host_agent,app_agent,api}.yaml and ufo/prompts/apps/*/api.yaml) to macOS
and iWork. The three settings differ only in the knowledge and API sections (paper §5.1):
  s1  GUI-only                   GUI APIs
  s2  GUI-only + Nav.forest      GUI APIs, plus the navigation forest as knowledge (no visit)
  s3  GUI + DMI                  GUI APIs (slow path) + visit / further_query / state & observation APIs
"""
from __future__ import annotations

HOST_SYSTEM = """- You are the HostAgent of a UI-focused agent framework for macOS. You coordinate an AppAgent that operates one application.
- Your responsibilities:
  1. Understand the user request and the current state of the application from the screenshot.
  2. Turn the request into the sub-task for the AppAgent working in {app}. If the request can be done in this single application, the sub-task may simply be the request itself. Do not give coordinates, keyboard shortcuts or other implementation details; only approximate positional descriptions.
  3. When the AppAgent reports that it has finished, verify from the screenshot and the step history whether the whole user request is complete.
- The application is already open and in front: {app}.{visit_note}
- Respond only with a JSON object with the keys:
  "Observation": what you see that is relevant to the request,
  "Thought": your reasoning,
  "CurrentSubtask": the sub-task for the AppAgent ("" when the request is complete),
  "Message": a list of tips for the AppAgent (may be empty),
  "Status": "ASSIGN" to (re)assign the sub-task, "FINISH" when the user request is complete, "FAIL" if it cannot be completed."""

VISIT_NOTE = """ The AppAgent can use the visit interface: it names a functional control of the app and deterministic code navigates to it and operates it."""

APP_SYSTEM = """- You are the AppAgent of a UI-focused agent framework for macOS. You complete the sub-task the HostAgent assigned in the application {app}.
- You get the current screenshot of the application window: the left half is the clean window, the right half the same window with every visible control item boxed and labelled with letters. From the second step on, you also get the previous step's screenshot with the controls you acted on boxed in red, so you can compare before and after.
- You get the list of control items on the current screen: {{label, control_text, control_type, datavalue}}. datavalue is the control's current value (its text, the selected item, on/off, a scroll position, a table cell's content); it is left out when empty. Empty table cells are listed together as (control_text, label) pairs, where control_text is the cell address such as "B4". Labels are letters and change every step. Only controls that are visible right now are labelled.
- You get the history of your previous steps (thoughts, actions and their results). Use it to check whether earlier actions took effect and do not repeat actions that already worked.

## APIs
{apis}
{knowledge}
## Status
- "CONTINUE": the sub-task needs further actions; give the actions to take now.
- "FINISH": the sub-task is complete. Only output FINISH after you have observed the effect of your last action on the screen; when you output FINISH, give no actions.
- "FAIL": the sub-task cannot be completed (e.g. the same action repeatedly has no effect).

## Rules
- Respond only with a JSON object with the keys:
  "Observation": the current state of the application relevant to the sub-task,
  "Thought": your reasoning for this step,
  "Actions": the list of actions to execute now, in order; each is {{"Function": <API name>, "ControlLabel": <label or "">, "Args": <JSON object as a string, e.g. "{{\\"button\\": \\"left\\"}}">}},
  "Status": one of CONTINUE, FINISH, FAIL,
  "Plan": the remaining steps after this one ("<FINISH>" if none),
  "Comment": a short summary of progress; when finishing, summarize what was done.
- Several GUI actions may be given in one response only if every control they use is in the current control list (an action sequence).
- Act on a labelled control through its label. Use click_on_coordinates only for something you can see in the screenshot that has no label.
- Lists and menus may hold more items than are visible, and items out of view have no label. To reach them, scroll with wheel_mouse_input over the list or its scroll bar; in an open menu or list you can also type the first letters of the item, or use the arrow keys and press return.{rules}
- Do not save, close, export, share or print documents unless the request asks for it.
- The application's starting state may be arbitrary; select the object you need to operate on first when necessary."""

GUI_APIS = """- click_input(ControlLabel, Args: {"button": "left"|"right", "double": false}): click a control item.
- click_on_coordinates(Args: {"x": 0..1, "y": 0..1, "button": "left", "double": false}): click a point given as fractions of the width and height of the clean screenshot (top-left is 0,0). Use it for things that are not in the control list, e.g. a position in the document.
- drag_on_coordinates(Args: {"start_x": 0..1, "start_y": 0..1, "end_x": 0..1, "end_y": 0..1}): drag with the left button, fractions of the clean screenshot.
- set_edit_text(ControlLabel, Args: {"text": "..."}): replace the text of an editable control (TextField/TextArea/ComboBox).
- keyboard_input(Args: {"keys": "cmd+b"}): press a key or shortcut, e.g. "cmd+a", "return", "escape", "shift+right". Shortcuts are not verified and can be error-prone.
- type_text(Args: {"text": "..."}): type text at the current insertion point.
- wheel_mouse_input(ControlLabel, Args: {"wheel_dist": -5}): scroll over a control (negative scrolls down)."""

DMI_APIS = """- visit(Args: {"target_funcs": [...]}) — declarative access. ControlLabel must be "". target_funcs is a JSON array executed in order; each element is one of:
    {"id": <number>}                                  click the functional control with that id in the navigation forest
    {"id": <number>, "text": "<text>"}                for an Edit control: enter (overwrite) the text
    {"id": <number>, "entry_ref_id": [<ref>, ...]}    for a control inside a shared subtree: the reference stub(s) to enter it, from the main tree inwards
    {"shortcut_key": "<keys>"}                        e.g. "cmd+s"; use only when no control can do it
  The executor navigates to each control from the current screen by itself (opening menus, inspector tabs, popovers), then clicks it or enters the text. Give only functional (leaf) controls; navigation (non-leaf) controls are ignored. Use visit for any control that appears in the navigation forest, whether or not it is on the screen now.
- further_query(Args: {"ids": [<number>, ...]}) — return the full sub-structure below these forest nodes when the core topology is not enough; [-1] returns the whole forest.
- select_lines(ControlLabel, Args: {"start": 1, "end": 2}): select lines (1-based, inclusive) of a text control on the current screen.
- select_paragraphs(ControlLabel, Args: {"start": 1, "end": 1}): select non-empty paragraphs (1-based) of a text control.
- select_controls(Args: {"labels": ["A", "B"]}): select one or several controls (e.g. objects on the canvas).
- set_scrollbar_pos(ControlLabel, Args: {"vertical": 0..100, "horizontal": 0..100}): scroll the scroll area containing the control to a percentage.
- get_texts(ControlLabel, Args: {}): read the full text of a control (active mode).
- set_toggle_state(ControlLabel, Args: {"on": true}): set a checkbox / toggle to on or off.
- set_texts(ControlLabel, Args: {"text": "..."}): set the value of a text control directly."""

DMI_RULES = """
- visit may not be combined with any other API in the same response (it may contain several commands and edit-text commands itself).
- If the control you need is not in the navigation forest but may sit under a node marked "...", call further_query on that node first, then visit the returned id. After a visit that changes what is on screen, observe the result in the next step before acting further.
- Prefer visit over sequences of GUI clicks whenever the needed controls are in the navigation forest. If visit cannot do it, fall back to the GUI APIs.
- The state and observation APIs act only on controls of the current screen, by their letter label; never pass forest ids to them."""

FOREST_KNOWLEDGE = """
## Navigation forest of {app}
The navigation tree/forest below shows how the app's controls lead to one another. Each control is written as name(type)(desc:...)_id[children]; controls with [children] are navigation controls (non-leaf), controls without children are functional controls (leaf). A CheckBox is always functional: clicking it toggles it, and its [children] are options it shows when on. A node whose children end in "..." (for example Fontfamily(desc:Choose the font family.)_<id>[...]) has more children than shown here: call further_query with its id to get them and their ids. The forest has one main tree (root "Root") and possibly shared subtrees that are entered through reference stubs.
Reference stubs into shared subtrees: {entry_refs}
{forest}"""

FOREST_AS_KNOWLEDGE_NOTE = """
The forest is reference knowledge only: there is no visit API in this setting, so reach controls step by step with the GUI APIs."""


def app_system(app: str, setting: str, forest_text: str = "", entry_refs: str = "") -> str:
    knowledge = ""
    if setting in ("s2", "s3"):
        knowledge = FOREST_KNOWLEDGE.format(app=app, forest=forest_text, entry_refs=entry_refs)
        if setting == "s2":
            knowledge += FOREST_AS_KNOWLEDGE_NOTE
    apis = GUI_APIS + ("\n" + DMI_APIS if setting == "s3" else "")
    return APP_SYSTEM.format(app=app, apis=apis, knowledge=knowledge, rules=DMI_RULES if setting == "s3" else "")


def host_system(app: str, setting: str) -> str:
    return HOST_SYSTEM.format(app=app, visit_note=VISIT_NOTE if setting == "s3" else "")


APP_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["Observation", "Thought", "Actions", "Status", "Plan", "Comment"],
    "properties": {
        "Observation": {"type": "string"}, "Thought": {"type": "string"},
        "Actions": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["Function", "ControlLabel", "Args"],
            "properties": {"Function": {"type": "string"}, "ControlLabel": {"type": "string"}, "Args": {"type": "string"}}}},
        "Status": {"type": "string", "enum": ["CONTINUE", "FINISH", "FAIL"]},
        "Plan": {"type": "string"}, "Comment": {"type": "string"},
    },
}
HOST_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["Observation", "Thought", "CurrentSubtask", "Message", "Status"],
    "properties": {
        "Observation": {"type": "string"}, "Thought": {"type": "string"}, "CurrentSubtask": {"type": "string"},
        "Message": {"type": "array", "items": {"type": "string"}},
        "Status": {"type": "string", "enum": ["ASSIGN", "FINISH", "FAIL"]},
    },
}
