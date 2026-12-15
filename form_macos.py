"""Small AppKit form for manual testing or trusted macOS sessions."""
import os

import AppKit as kit
from Foundation import NSObject


class Controller(NSObject):
    def apply_(self, sender):
        status.setStringValue_(entry.stringValue())


app = kit.NSApplication.sharedApplication()
app.setActivationPolicy_(kit.NSApplicationActivationPolicyRegular)
window = kit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
    ((100, 100), (380, 240)),
    kit.NSWindowStyleMaskTitled | kit.NSWindowStyleMaskClosable,
    kit.NSBackingStoreBuffered, False)
window.setTitle_(os.environ.get("LAB_TITLE", "AT-SPI Lab"))
controller = Controller.alloc().init()
entry = kit.NSTextField.alloc().initWithFrame_(((20, 180), (340, 26)))
entry.setAccessibilityLabel_("Message")
button = kit.NSButton.alloc().initWithFrame_(((20, 130), (120, 34)))
button.setTitle_("Apply")
button.setTarget_(controller)
button.setAction_("apply:")
status = kit.NSTextField.labelWithString_("Waiting")
status.setFrame_(((20, 90), (340, 26)))
password = kit.NSSecureTextField.alloc().initWithFrame_(((20, 40), (340, 26)))
password.setStringValue_("demo-secret")
for control in (entry, button, status, password):
    window.contentView().addSubview_(control)
window.center()
window.makeKeyAndOrderFront_(None)
app.activateIgnoringOtherApps_(True)
app.run()
