"""Small in-process pyatspi double for cross-platform testing."""
for key in "defunct enabled sensitive showing focused editable checked selected expanded active".split():
    globals()["STATE_" + key.upper()] = key


class Node:
    def __init__(self, role, name, *children, text=None, click=None):
        self.role, self.name, self.children = role, name, children
        self.text, self.click = text, click
        self.flags = {"enabled", "sensitive", "showing"}
        if text is not None:
            self.flags.add("editable")

    def getRoleName(self): return self.role
    def getState(self): return self
    def contains(self, key): return key in self.flags
    def __getitem__(self, index): return self.children[index]
    @property
    def childCount(self): return len(self.children)
    def get_interfaces(self):
        return ["Component"] + (["Text", "EditableText"] if self.text is not None else [])

    def queryAction(self):
        if not self.click:
            raise NotImplementedError
        return self

    nActions = 1
    def getName(self, i): return "click"
    def doAction(self, i):
        self.click()
        return True

    def queryText(self):
        if self.text is None:
            raise NotImplementedError
        return self

    queryEditableText = queryText
    @property
    def characterCount(self): return len(self.text)
    def getText(self, a, b): return self.text[a:b]
    def setTextContents(self, text):
        self.text = text
        return True

    def queryComponent(self): return self
    def grabFocus(self):
        self.flags.add("focused")
        return True


entry = Node("text", "Message", text="")
status = Node("label", "Waiting")
button = Node("push button", "Apply", click=lambda: setattr(status, "name", entry.text))
window = Node("frame", "AT-SPI Lab", entry, button, status,
              Node("password text", "hidden", text="demo-secret"))


class Registry:
    @staticmethod
    def getDesktop(index):
        return [Node("application", "Demo", window)]
