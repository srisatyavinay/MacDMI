"""Prompts for the UFO2-style HostAgent and AppAgent, adapted from upstream DMI
(ufo/prompts/share/base/{host_agent,app_agent,api}.yaml and ufo/prompts/apps/*/api.yaml) to macOS
and iWork. The three settings differ only in the knowledge and API sections (paper §5.1):
  s1  GUI-only                   GUI APIs
  s2  GUI-only + Nav.forest      GUI APIs, plus the navigation forest as knowledge (no visit)
  s3  GUI + DMI                  GUI APIs (slow path) + visit / further_query / state & observation APIs
  s4  GUI + DMI, retrieved       as s3, but instead of the core topology the AppAgent gets the forest controls
                                 retrieved for its sub-task (embeddings) and a search_controls API (our extension)
Prompt versions: v1 (main1) as above; v2 adds upstream's AppAgent in-context examples (all settings) and its
per-app visit rules (S3/S4), which v1 left out (ufo/prompts/examples/visual/app_agent_example_as.yaml,
ufo/prompts/apps/*/api.yaml; OS_DIFFERENCES §4c).
"""
from __future__ import annotations

import json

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

SEARCH_API = """
- search_controls(Args: {"query": "..."}) — search the app's full navigation forest by meaning; the best-matching functional controls, with their ids and paths, are added to the retrieved controls shown from the next step on."""

RETRIEVED_KNOWLEDGE = """
## Navigation forest of {app} (retrieved)
You do not see the whole navigation forest. Each step's prompt has a section "Controls retrieved from the navigation forest": the functional (leaf) controls of {app} that best match your sub-task, found by semantic search. Each is written as name(type)(desc:...)_id  path: Parent_id > ... > Parent_id; the path lists the navigation controls that lead to it (menus, inspector tabs, popovers). A control inside a shared subtree also shows [entry_ref_id: [...]]: pass it in its visit command. The list is ranked by similarity, not checked: read the names, descriptions and paths before choosing, and never visit a control only because it is first."""

S4_RULES = """
- If the control you need is not among the retrieved controls, call search_controls with the words {app} would use for it (menu, tab or button names, or what you see on screen), not the user's wording. To list every option under a navigation control from a path (for example all items of a popup), call further_query with that path node's id. A missing control does not mean the app cannot do it: search again or use the GUI APIs."""

FOREST_AS_KNOWLEDGE_NOTE = """
The forest is reference knowledge only: there is no visit API in this setting, so reach controls step by step with the GUI APIs."""


# Upstream api.yaml rules 1-3, 6, 11, 12 (condensed; macOS: the executor already presses Return after edit text).
VISIT_RULES_UPSTREAM = """
- Build target_funcs from functional controls only: the executor walks the path itself, so never list navigation controls or shortcut keys to "walk the path". When the sub-task needs several functional controls, declare them all in one target_funcs array in execution order instead of one per turn; put a prerequisite first (e.g. [{"id": 280}, {"id": 300}] when 300 only becomes enabled after 280).
- Toggles (checkboxes, checkmarked menu items, style buttons such as bold) flip their current state: check their state in the screenshot or control list first, and do not access one that is already as wanted; to turn several off, access each that is on.
- A modal dialog or sheet blocks controls outside it: confirm or close it before accessing others.
- The forest may be incomplete, and a newly opened window may show default values you cannot know: access the modelled controls first, then decide the next step from what you observe.
- If several ways can do the task, choose the most reliable one."""

# Upstream's AppAgent examples (the same file for every setting), translated to this response schema and to macOS:
# letter labels, our API names and keys, and Status FINISH only in a response without actions (this harness
# observes the last action before finishing). Apps are generic; none is Pages, Numbers or Keynote.
_EXAMPLES = [
    ("Please send an email to jack@example.com to thank him for his contribution to the open-source project. My name is Zac.",
     "Compose an email to Jack (jack@example.com) in the mail app thanking him for his open-source contribution, signed Zac.",
     {"Observation": "The mail app's main window is open; no new-message window is open yet.",
      "Thought": "The visit interface is unavailable, so I use the GUI APIs. The New Message button is in the control list; I click it to open a new message.",
      "Actions": [{"Function": "click_input", "ControlLabel": "A", "Args": "{\"button\": \"left\", \"double\": false}"}],
      "Status": "CONTINUE", "Plan": "(1) Enter the recipient. (2) Enter the subject. (3) Enter the body. (4) Send only if asked.",
      "Comment": "Opening a new message window."},
     "If visit is unavailable (no navigation forest is given), use only the GUI APIs; a control that is not on the screen must be navigated to first."),
    ("Draft an email to Amy to ask her how she feels about the new project.",
     "Draft an email to amy@example.com in the mail app asking how she feels about the new project.",
     {"Observation": "A new-message window is open with To, Subject and body fields.",
      "Thought": "visit is available and the three fields are functional (Edit) controls in the forest, so I fill all three in one visit call.",
      "Actions": [{"Function": "visit", "ControlLabel": "", "Args": json.dumps({"target_funcs": [
          {"id": 33, "text": "amy@example.com"}, {"id": 34, "text": "Your thoughts on the new project"},
          {"id": 36, "text": "Dear Amy,\n\nHow do you feel about the new project? Let me know of any concerns.\n\nBest regards"}]})}],
      "Status": "CONTINUE", "Plan": "<FINISH>", "Comment": "All fields filled in one visit; the user did not ask to send, so I finish after checking the screen."},
     "Whether an edit needs Return to take effect depends on the control; for fields the executor presses Return itself."),
    ("Send Tom a message with the text of framework.txt.", "Extract the full text of framework.txt.",
     {"Observation": "framework.txt is open in the text editor; its text area is in the control list.",
      "Thought": "get_texts reads the whole text of the text area, which completes this sub-task.",
      "Actions": [{"Function": "get_texts", "ControlLabel": "C", "Args": "{}"}],
      "Status": "CONTINUE", "Plan": "<FINISH>", "Comment": "Reading the document text."},
     "A document's main text area can be read with get_texts."),
    ("Search for the word 'UFO' in the document.", "Search for the word 'UFO' in the document in the text editor.",
     {"Observation": "The find bar is open and 'UFO' is already typed.",
      "Thought": "The functional control Find Next has id 66 in the navigation forest; I access it directly with visit.",
      "Actions": [{"Function": "visit", "ControlLabel": "", "Args": json.dumps({"target_funcs": [{"id": 66}]})}],
      "Status": "CONTINUE", "Plan": "<FINISH>", "Comment": "Searching; I finish once the result is on screen."}, ""),
    ("Remind me to get the party dinner (5 people) ready before 5 PM today, with steps and notes.",
     "Add the task 'Get party dinner (5 people) ready before 5 PM today' in the reminders app, then add steps and notes.",
     {"Observation": "The reminders app is open with a field for a new reminder at the bottom.",
      "Thought": "visit is unavailable, so I type the task into the new-reminder field and press return, in one action sequence.",
      "Actions": [{"Function": "set_edit_text", "ControlLabel": "S", "Args": json.dumps({"text": "Get party dinner (5 people) ready before 5 PM today"})},
                  {"Function": "keyboard_input", "ControlLabel": "", "Args": json.dumps({"keys": "return"})}],
      "Status": "CONTINUE", "Plan": "(1) Open the new reminder's details. (2) Add the steps one by one. (3) Add the note.",
      "Comment": "Creating the reminder; details follow."}, "Add each step one by one."),
    ("Scroll to the middle of the slide list.", "Scroll to the middle of the slide list.",
     {"Observation": "Several slides are listed; the control list has a scroll bar labelled AE.",
      "Thought": "set_scrollbar_pos on the scroll bar's control moves straight to 50%.",
      "Actions": [{"Function": "set_scrollbar_pos", "ControlLabel": "AE", "Args": json.dumps({"vertical": 50})}],
      "Status": "CONTINUE", "Plan": "<FINISH>", "Comment": "Scrolling to the middle."}, ""),
    ("Give the first slide the title 'Project Update'.", "Type the title 'Project Update' on the first slide.",
     {"Observation": "The first slide is visible; its title placeholder is on the canvas but not in the control list.",
      "Thought": "The placeholder has no label, so I click it by coordinates, about (0.35, 0.4) of the window, to activate it.",
      "Actions": [{"Function": "click_on_coordinates", "ControlLabel": "", "Args": json.dumps({"x": 0.35, "y": 0.4, "button": "left", "double": False})}],
      "Status": "CONTINUE", "Plan": "(1) Type 'Project Update' into the activated title.", "Comment": "Activating the title placeholder."},
     "Use click_on_coordinates only for something visible that is not in the control list."),
    ("Select the two text boxes visible on the slide.", "Select the two text boxes visible on the slide.",
     {"Observation": "Both text boxes are in the control list, labelled A and C.",
      "Thought": "select_controls selects several controls at once, more reliably than shift-clicking.",
      "Actions": [{"Function": "select_controls", "ControlLabel": "", "Args": json.dumps({"labels": ["A", "C"]})}],
      "Status": "CONTINUE", "Plan": "<FINISH>", "Comment": "Selecting both text boxes."},
     "Prefer select_controls to shortcut keys for multiple selection when the controls are in the list."),
    ("Make the text of the target object light green.", "First select the object, then access the light green text color control.",
     {"Observation": "The target object is not selected; the light green control is not on screen.",
      "Thought": "The object is not in the navigation forest, so I select it with a GUI click first. visit may not be combined with GUI APIs in one response, so the color comes next turn.",
      "Actions": [{"Function": "click_input", "ControlLabel": "BF", "Args": "{\"button\": \"left\", \"double\": false}"}],
      "Status": "CONTINUE", "Plan": "(1) Check the object is selected. (2) visit the light green control.", "Comment": "Selecting the object."},
     "Select with the GUI APIs first, then use visit in the next response."),
    ("Make the text of the target object light green.", "First select the object, then access the light green text color control.",
     {"Observation": "The previous click selected the object, as the screenshot shows. The light green control is not on screen but is in the navigation forest.",
      "Thought": "I access the control directly with visit; there is no need to output a series of navigation clicks.",
      "Actions": [{"Function": "visit", "ControlLabel": "", "Args": json.dumps({"target_funcs": [{"id": 1000}]})}],
      "Status": "CONTINUE", "Plan": "Check that the text is light green, then finish.", "Comment": "Applying the color."},
     "If the sub-task can be done through visit, call it directly instead of a series of navigation clicks; ControlLabel is \"\"."),
]
APP_EXAMPLES = "\n\n## Examples\n" + "\n\n".join(
    f"Example {i}\nUser request: {req}\nSub-task: {sub}\nResponse: {json.dumps(resp, ensure_ascii=False)}"
    + (f"\nTip: {tip}" if tip else "") for i, (req, sub, resp, tip) in enumerate(_EXAMPLES, 1))


def app_system(app: str, setting: str, forest_text: str = "", entry_refs: str = "", version: str = "v1") -> str:
    knowledge, apis, rules = "", GUI_APIS, ""
    if setting in ("s2", "s3"):
        knowledge = FOREST_KNOWLEDGE.format(app=app, forest=forest_text, entry_refs=entry_refs)
        if setting == "s2":
            knowledge += FOREST_AS_KNOWLEDGE_NOTE
    if setting in ("s3", "s4"):
        apis, rules = GUI_APIS + "\n" + DMI_APIS, DMI_RULES
    if setting == "s4":
        knowledge = RETRIEVED_KNOWLEDGE.format(app=app)
        apis = apis.replace("when the core topology is not enough", "(for example all options of a popup)") + SEARCH_API
        rules = rules.replace('If the control you need is not in the navigation forest but may sit under a node marked "...", '
                              'call further_query on that node first, then visit the returned id. ', "") + S4_RULES.format(app=app)
    if version == "v2" and setting in ("s3", "s4"):
        rules += VISIT_RULES_UPSTREAM
    return APP_SYSTEM.format(app=app, apis=apis, knowledge=knowledge, rules=rules) + (APP_EXAMPLES if version == "v2" else "")


def host_system(app: str, setting: str) -> str:
    return HOST_SYSTEM.format(app=app, visit_note=VISIT_NOTE if setting in ("s3", "s4") else "")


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
