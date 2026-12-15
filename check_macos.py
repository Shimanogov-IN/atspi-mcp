"""Exercise PyObjC bindings and run the live test only on trusted hosts."""
import os
import subprocess
import sys
import unittest

from macos_backend import Backend, ax


def main():
    app = ax.AXUIElementCreateApplication(os.getpid())
    assert app is not None
    ax.AXUIElementSetMessagingTimeout(app, 1.0)
    # Check that the installed PyObjC metadata handles output parameters.
    for result in (
        ax.AXUIElementCopyAttributeValue(app, "AXRole", None),
        ax.AXUIElementGetAttributeValueCount(app, "AXChildren", None),
        ax.AXUIElementCopyAttributeValues(app, "AXChildren", 0, 1, None),
        ax.AXUIElementCopyActionNames(app, None),
        ax.AXUIElementIsAttributeSettable(app, "AXValue", None),
    ):
        error, _ = result
        assert isinstance(error, int)
    if not ax.AXIsProcessTrusted():
        with unittest.TestCase().assertRaises(PermissionError):
            Backend().refresh()
        print("::notice::Accessibility permission unavailable. Live AppKit tests skipped.")
        return
    subprocess.run([sys.executable, "test_mcp.py"], check=True,
                   env=dict(os.environ, TEST_NATIVE="1"))


if __name__ == "__main__":
    main()
