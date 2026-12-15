"""macOS Accessibility adapter using PyObjC."""
import ApplicationServices as ax
from AppKit import NSWorkspace

ROLES = {"AXWindow": "frame", "AXStaticText": "label", "AXButton": "button",
         "AXTextField": "text", "AXTextArea": "text", "AXLink": "link",
         "AXWebArea": "document"}
TEXT_ROLES = {"AXTextField", "AXTextArea", "AXComboBox"}


def attribute(obj, key, default=None):
    err, value = ax.AXUIElementCopyAttributeValue(obj, key, None)
    if err == ax.kAXErrorSuccess:
        return value
    if err in (ax.kAXErrorAttributeUnsupported, ax.kAXErrorNoValue):
        return default
    raise ValueError(f"Cannot read {key} (AX error {err}). Inspect again.")


def writable(obj, key):
    err, flag = ax.AXUIElementIsAttributeSettable(obj, key, None)
    return err == ax.kAXErrorSuccess and bool(flag)


class Backend:
    def refresh(self):
        if not ax.AXIsProcessTrusted():
            raise PermissionError(
                "Allow the process launching this server in System Settings > "
                "Privacy & Security > Accessibility, then restart the client."
            )

    def windows(self):
        for app in NSWorkspace.sharedWorkspace().runningApplications():
            try:
                obj = ax.AXUIElementCreateApplication(app.processIdentifier())
                ax.AXUIElementSetMessagingTimeout(obj, 1.0)
                for window in attribute(obj, "AXWindows", ()):
                    yield app.localizedName(), Node(window)
            except ValueError:
                yield None, None


class Node:
    def __init__(self, obj):
        self.obj = obj

    def identity(self):
        kind = attribute(self.obj, "AXRole")
        if not kind:
            raise ValueError("Missing accessibility role.")
        if kind == "AXSecureTextField" or attribute(self.obj, "AXSubrole") == "AXSecureTextField":
            return "password text", ""
        name = attribute(self.obj, "AXTitle") or attribute(self.obj, "AXDescription")
        if not name and kind == "AXStaticText":
            name = attribute(self.obj, "AXValue")
        return ROLES.get(kind, kind.removeprefix("AX").lower()), str(name or "")

    def editable(self):
        return (attribute(self.obj, "AXRole") in TEXT_ROLES
                and attribute(self.obj, "AXSubrole") != "AXSecureTextField"
                and writable(self.obj, "AXValue"))

    def states(self):
        flags = [name for key, name in (("AXEnabled", "enabled"), ("AXFocused", "focused"),
                                        ("AXSelected", "selected"), ("AXExpanded", "expanded"))
                 if attribute(self.obj, key)]
        if self.editable():
            flags.append("editable")
        return flags

    def interfaces(self):
        out = ["Component"]
        if self.editable():
            out.extend(["Text", "EditableText"])
        elif attribute(self.obj, "AXRole") in TEXT_ROLES | {"AXStaticText"}:
            out.append("Text")
        return out

    def children(self):
        err, count = ax.AXUIElementGetAttributeValueCount(self.obj, "AXChildren", None)
        if err in (ax.kAXErrorAttributeUnsupported, ax.kAXErrorNoValue):
            return 0, self.child
        if err:
            raise ValueError(f"Cannot count children (AX error {err}).")
        return count, self.child

    def child(self, index):
        err, items = ax.AXUIElementCopyAttributeValues(self.obj, "AXChildren", index, 1, None)
        if err or not items:
            raise ValueError("Child unavailable.")
        return Node(items[0])

    def actions(self):
        err, names = ax.AXUIElementCopyActionNames(self.obj, None)
        return [] if err else list(names or ())

    def perform(self, action):
        return ax.AXUIElementPerformAction(self.obj, action) == ax.kAXErrorSuccess

    def read(self, start, length):
        value = attribute(self.obj, "AXValue")
        if not isinstance(value, str):
            raise ValueError("Element has no text value.")
        return value[start:start + length], len(value)

    def set_text(self, text):
        return self.editable() and ax.AXUIElementSetAttributeValue(
            self.obj, "AXValue", text) == ax.kAXErrorSuccess

    def focus(self):
        return ax.AXUIElementSetAttributeValue(self.obj, "AXFocused", True) == ax.kAXErrorSuccess
