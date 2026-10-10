"""Declarative primitives: access / set_state / observe (the 'DMI' part).

The LLM states what it wants; navigation, verification and error reporting are
deterministic. Declarations can be batched in one call (`declare`).
"""
from __future__ import annotations

from .extract import Control
from .resolver import DMIError, Resolver

TRUE = {True, 1, "1", "true", "on", "yes", "checked", "selected"}
BOOLEAN_ROLES = {"CheckBox", "RadioButton", "MenuItem", "Tab"}


def _checked(c: Control) -> bool:
    if c.role == "MenuItem":
        return bool(c.mark)
    if c.role in ("CheckBox", "RadioButton", "Tab"):
        v = c.value
        return v in (1, 1.0, True, "1") or (c.role != "CheckBox" and c.selected)
    return False


def _state(c: Control) -> dict:
    s = {"id": c.id, "role": c.role, "label": c.label, "enabled": c.enabled}
    if c.role in BOOLEAN_ROLES:
        s["checked"] = _checked(c)
    if c.value not in (None, ""):
        s["value"] = c.value
    return s


class DMI:
    def __init__(self, app, forest: dict, graph: dict | None = None, **kw):
        self.app = app
        self.r = Resolver(app, forest, graph, **kw)

    # ---- the three declarations ------------------------------------------
    def access(self, target: str) -> dict:
        """Make `target` reachable and activate it (press / focus)."""
        snap = self.r.reach(target)
        before = set(snap.controls)
        c = snap.controls[target]
        if c.role in ("TextField", "TextArea", "ComboBox"):
            snap.nodes[target].focus()
        else:
            self.r.press_checked(snap, target)
        self.app.wait(0.3)
        after = self.r.snap()
        opened = [x.label for x in after.controls.values() if x.id not in before and x.role in ("Window", "Sheet")]
        out = {"op": "access", "target": c.label, "changed": set(after.controls) != before or
               (target in after and _state(after.controls[target]) != _state(c))}
        if opened:
            out["opened"] = opened
        return out

    def set_state(self, target: str, value) -> dict:
        """Reach `target`, set it to `value`, then read it back to verify."""
        snap = self.r.reach(target)
        c = snap.controls[target]
        node = snap.nodes[target]
        if c.role in BOOLEAN_ROLES:
            want = value in TRUE if not isinstance(value, bool) else value
            if _checked(c) != want:
                self.r.press_checked(snap, target)
                self.app.wait(0.3)
            got = self.r.read_fresh(target)
            if got is None or _checked(got) != want:
                raise DMIError("VERIFY_FAILED", f"{c.label!r} is not {'on' if want else 'off'} after the action",
                               expected=want, observed=_checked(got) if got else None,
                               hint="radio-style items cannot be switched off directly; select the alternative instead")
        elif c.role in ("TextField", "TextArea", "ComboBox", "Slider", "Stepper"):
            if not node.set_value(value):
                raise DMIError("VERIFY_FAILED", f"{c.label!r} rejected the value", expected=value)
            self.app.wait(0.2)
            got = self.r.poll(target)[1]
            if got is None or str(got.value) != str(value):
                raise DMIError("VERIFY_FAILED", f"{c.label!r} holds a different value", expected=value,
                               observed=got.value if got else None)
        elif c.role in ("PopUpButton", "MenuButton"):
            self.r.press_checked(snap, target)
            self.app.wait(0.3)
            s2 = self.r.snap()
            opt = next((x for x in s2.controls.values() if x.role == "MenuItem" and x.label == str(value)
                        and x.parent_id in (target, None) and x.kind == "window"), None)
            if opt is None:
                self.app.press_keys("escape")
                raise DMIError("NOT_FOUND", f"option {value!r} not offered by {c.label!r}",
                               observed=[x.label for x in s2.controls.values() if x.role == "MenuItem" and x.kind == "window"][:12])
            self.r.press_checked(s2, opt.id)
            self.app.wait(0.3)
        else:
            raise DMIError("BAD_TARGET", f"{c.role} {c.label!r} has no settable state; use access")
        final = self.r.read_fresh(target) if c.role in BOOLEAN_ROLES else self.r.poll(target)[1]
        return {"op": "set_state", **(_state(final) if final else {"target": c.label})}

    def observe(self, target: str) -> dict:
        """Return the current state of `target` (navigating to it if needed)."""
        return {"op": "observe", **_state(self.r.read_fresh(target))}

    # ---- batch -----------------------------------------------------------
    def declare(self, declarations: list[dict]) -> list[dict]:
        """Run declarations in order; stop at the first failure and report it."""
        results = []
        for i, d in enumerate(declarations):
            try:
                if "set_state" in d:
                    r = self.set_state(d["set_state"], d.get("value"))
                elif "access" in d:
                    r = self.access(d["access"])
                elif "observe" in d:
                    r = self.observe(d["observe"])
                else:
                    raise DMIError("BAD_DECLARATION", f"declaration {i} needs one of access / set_state / observe")
                results.append({"ok": True, **r})
            except DMIError as e:
                results.append({"ok": False, "index": i, "error": e.to_dict()})
                break
        return results
