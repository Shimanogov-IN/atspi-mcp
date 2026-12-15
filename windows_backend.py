"""Native Windows UI Automation. No mouse or keyboard emulation."""
import sys
from itertools import islice

sys.coinit_flags = 0  # UI Automation clients use a multithreaded COM apartment.
import uiautomation as uia
import comtypes.client

ROLES = {"Window": "frame", "Text": "label", "Edit": "text",
         "Button": "button", "Hyperlink": "link", "Document": "document"}
PATTERNS = {"invoke": ("Invoke", "Invoke"), "toggle": ("Toggle", "Toggle"),
            "select": ("SelectionItem", "Select"),
            "expand": ("ExpandCollapse", "Expand"),
            "collapse": ("ExpandCollapse", "Collapse")}


class Backend:
    def __init__(self):
        core = comtypes.client.GetModule("UIAutomationCore.dll")
        client = comtypes.client.CreateObject(core.CUIAutomation, interface=core.IUIAutomation)
        self.condition = client.CreateTrueCondition()

    def refresh(self):
        pass

    def windows(self):
        root = uia.GetRootControl()
        names = {p.pid: p.exeName for p in uia.GetProcesses(detailedInfo=False)}
        for window in islice(children(root), 256):
            try:
                if not window.IsOffscreen:
                    yield names.get(window.ProcessId) or window.ClassName, Node(window, self.condition)
            except Exception:
                yield None, None


def children(control):
    item = control.GetFirstChildControl()
    while item:
        yield item
        item = item.GetNextSiblingControl()


class Node:
    def __init__(self, obj, condition):
        self.condition = condition
        self.obj = obj

    def identity(self):
        if self.obj.IsPassword:
            return "password text", ""
        kind = self.obj.ControlTypeName.removesuffix("Control")
        return ROLES.get(kind, kind.lower()), self.obj.Name or ""

    def pattern(self, name):
        return self.obj.GetPattern(getattr(uia.PatternId, name + "Pattern"))

    def states(self):
        flags = []
        if self.obj.IsEnabled:
            flags.append("enabled")
        if not self.obj.IsOffscreen:
            flags.append("showing")
        if self.obj.HasKeyboardFocus:
            flags.append("focused")
        if not self.obj.IsPassword:
            value = self.pattern("Value")
            if value and not value.IsReadOnly:
                flags.append("editable")
        return flags

    def interfaces(self):
        out = ["Component"]
        value = self.pattern("Value")
        if value:
            out.extend(["Text", "Value"])
            if not value.IsReadOnly:
                out.append("EditableText")
        elif self.pattern("Text") or self.obj.ControlTypeName == "TextControl":
            out.append("Text")
        return out

    def children(self):
        # TreeScope_Children = 2. Fetch siblings in one COM call, and only
        # materialize the controls requested by this page of inspect_tree.
        items = self.obj.Element.FindAll(2, self.condition)

        def at(index):
            control = uia.Control.CreateControlFromElement(items.GetElement(index))
            return Node(control, self.condition)

        return items.Length, at

    def actions(self):
        return [name for name, (pattern, _) in PATTERNS.items() if self.pattern(pattern)]

    def perform(self, action):
        pattern, method = PATTERNS[action]
        return getattr(self.pattern(pattern), method)()

    def read(self, start, length):
        value = self.pattern("Value")
        if value:
            text = value.Value
        elif (pattern := self.pattern("Text")):
            text = pattern.DocumentRange.GetText(-1)
        elif self.obj.ControlTypeName == "TextControl":
            text = self.obj.Name
        else:
            raise ValueError("Element has no readable text.")
        text = text or ""
        return text[start:start + length], len(text)

    def set_text(self, text):
        return self.pattern("Value").SetValue(text)

    def focus(self):
        return self.obj.SetFocus()
