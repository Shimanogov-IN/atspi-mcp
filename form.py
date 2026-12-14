"""GTK fixture used only by the isolated integration test."""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

window = Gtk.Window(title="AT-SPI Lab")
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
entry = Gtk.Entry()
entry.get_accessible().set_name("Message")
button = Gtk.Button(label="Apply")
status = Gtk.Label(label="Waiting")
password = Gtk.Entry()
password.set_visibility(False)
password.set_text("demo-secret")
button.connect("clicked", lambda *_: status.set_text(entry.get_text()))
for widget in (entry, button, status, password):
    box.add(widget)
window.add(box)
window.connect("destroy", Gtk.main_quit)
window.show_all()
Gtk.main()
