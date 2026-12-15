"""AT-SPI adapter. The in-memory test double implements the same API."""


class Backend:
    def __init__(self, demo=False):
        self.demo = demo
        if demo:
            import demo as api
        else:
            import pyatspi as api
        self.api = api

    def refresh(self):
        if not self.demo:
            from gi.repository import GLib
            ctx = GLib.MainContext.default()
            for _ in range(128):
                if not ctx.iteration(False):
                    break

    def windows(self):
        for app in self.api.Registry.getDesktop(0):
            try:
                for window in app:
                    yield app.name, Node(window, self.api)
            except Exception:
                yield None, None


class Node:
    def __init__(self, obj, api):
        self.obj = obj
        self.api = api

    def identity(self):
        role = self.obj.getRoleName()
        if self.obj.getState().contains(self.api.STATE_DEFUNCT):
            raise ValueError("Element disappeared. Inspect again.")
        return role, "" if role == "password text" else (self.obj.name or "")

    def states(self):
        s = self.obj.getState()
        return [k for k in ("enabled", "sensitive", "showing", "focused", "editable",
                            "checked", "selected", "expanded", "active")
                if s.contains(getattr(self.api, "STATE_" + k.upper()))]

    def actions(self):
        try:
            a = self.obj.queryAction()
        except NotImplementedError:
            return []
        return [a.getName(i) for i in range(min(a.nActions, 32))]

    def interfaces(self):
        return sorted(set(self.obj.get_interfaces()) &
                      {"Text", "EditableText", "Component", "Selection", "Value"})

    def children(self):
        return max(0, self.obj.childCount), self.child

    def child(self, index):
        return Node(self.obj[index], self.api)

    def read(self, start, length):
        t = self.obj.queryText()
        total = t.characterCount
        end = min(start + length, total)
        return t.getText(start, end) if start < end else "", total

    def perform(self, action):
        return self.obj.queryAction().doAction(self.actions().index(action))

    def set_text(self, text):
        return self.obj.queryEditableText().setTextContents(text)

    def focus(self):
        return self.obj.queryComponent().grabFocus()
