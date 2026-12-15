# AT-SPI MCP

Give an MCP client access to Linux desktop apps through their accessibility trees. The model can find windows, inspect controls, read text and optionally press buttons or edit fields. The server communicates over stdio and opens no network port.

| Where the apps run | What you can control |
| --- | --- |
| Linux desktop | Apps that expose AT-SPI on the same accessibility bus as the server. |
| Windows with WSL 2 and WSLg | Linux GUI apps running in WSL. Native Windows apps are outside the server's scope. |
| macOS | Native Mac apps are unsupported. They use [AXUIElement](https://developer.apple.com/documentation/applicationservices/axuielement). A Mac client can control Linux apps if it can launch this server inside their Linux desktop session and forward stdio. |

The instructions below cover Ubuntu 24.04 or 26.04 and Debian 12. The Firefox walkthrough was tested on Ubuntu 26.04 under WSLg.

## 1. Open a Linux terminal

**Linux desktop:** Open a terminal in your graphical session and go to step 2.

**Windows:** Open PowerShell and check your distributions.

```powershell
wsl --list --verbose
```

If Ubuntu is already listed with version 2, run `wsl -d Ubuntu`. If your distribution has a different name, use that name throughout. If you have no distribution yet, run `wsl --install -d Ubuntu` in an administrator PowerShell, restart if prompted, then open Ubuntu and finish creating your Linux user. See [Microsoft's WSLg guide](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gui-apps) for GUI prerequisites.

## 2. Install the server

Run these commands **inside Linux** as your regular desktop user. The system Python provides access to the distribution's AT-SPI bindings. Use Python 3.10 or later.

```sh
sudo apt-get update
sudo apt-get install -y git python3-venv python3-pyatspi at-spi2-core libglib2.0-bin gir1.2-gtk-3.0
cd "$HOME"
git clone https://github.com/Shimanogov-IN/atspi-mcp.git
cd atspi-mcp
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'import mcp, pyatspi; print("Python dependencies OK")'
```

Enable accessibility for this Linux session before launching the target app.

```sh
gdbus call --session --dest org.a11y.Bus --object-path /org/a11y/bus \
  --method org.freedesktop.DBus.Properties.Set org.a11y.Status IsEnabled '<true>'
```

An empty tuple `()` means the call succeeded. Start the included GTK form and leave its window open.

```sh
cd "$HOME/atspi-mcp"
.venv/bin/python form.py
```

## 3. Connect one MCP client

The client starts the server automatically. Pick **one** option below. The examples enable interaction for the form test. Omit `--allow-write` for read-only access. Write access applies to every accessible app in the session, so only enable it for a trusted client.

### Codex CLI on Linux

In a second terminal in the same desktop session, run

```sh
cd "$HOME/atspi-mcp"
codex mcp add atspi -- "$PWD/.venv/bin/python" "$PWD/server.py" --allow-write
codex mcp get atspi
```

### Codex on Windows with the server in WSL

Run this in **Windows PowerShell** with the Codex CLI on your PATH. It uses the default Linux user of the selected distribution. The form must be running as that user.

```powershell
$distro = "Ubuntu"
$linuxHome = (wsl.exe -d $distro --exec printenv HOME).Trim()
$repo = "$linuxHome/atspi-mcp"
codex mcp add atspi -- wsl.exe -d $distro --exec "$repo/.venv/bin/python" "$repo/server.py" --allow-write
codex mcp get atspi
```

### Other stdio clients on Linux

For clients that use `mcpServers`, merge the following entry into the client configuration. Replace both occurrences of `/home/user/atspi-mcp` with the output of `cd "$HOME/atspi-mcp" && pwd`. Use absolute paths.

```json
{
  "mcpServers": {
    "atspi": {
      "command": "/home/user/atspi-mcp/.venv/bin/python",
      "args": ["/home/user/atspi-mcp/server.py", "--allow-write"]
    }
  }
}
```

## 4. Check the connection

Reload the MCP client or start a new session. Ask the model to do the following.

> Use only the atspi MCP tools. Find the AT-SPI Lab window. Enter "Hello, world!" in Message, press Apply and read the updated label.

The label should change from **Waiting** to **Hello, world!**. In read-only mode, ask the model to list the windows and identify the Message field and Apply button instead.

## 5. Try Firefox

Use a Linux copy of Firefox. If needed, follow [Mozilla's Linux installation guide](https://support.mozilla.org/en-US/kb/install-firefox-linux). Launch it from the same Linux session with an isolated profile. If you unpacked a Mozilla archive, replace `firefox` with the full path to its executable.

```sh
profile=$(mktemp -d "$HOME/atspi-firefox.XXXXXX")
GNOME_ACCESSIBILITY=1 GTK_MODULES=atk-bridge firefox --no-remote --profile "$profile" about:blank
```

Complete Firefox's first-run prompts yourself. Then try this request.

> Use only atspi. In Firefox, focus the address bar, set its text to https://en.wikipedia.org/wiki/Main_Page and press the Go button. Find today's featured article, follow the article link and report the new page title.

The address bar may appear as an editable combo box. The Go button appears after the URL changes. Firefox often exposes links with the action `jump` and buttons with `press`. Use the names returned by the tree.

## Tools

| Tool | Purpose |
| --- | --- |
| `list_windows()` | List up to 128 top-level objects exported by applications. |
| `inspect_tree(id, depth=5, limit=80, offset=0)` | Read roles, names, states, actions and parent IDs. Continue with the node's ID and its next_offset. |
| `read_text(id, start=0, length=2000)` | Read a range of text using character offsets. |
| `perform_action(id, action)` | Invoke an exact action name advertised by an element. |
| `set_text(id, text)` | Replace the entire contents of an editable field. |
| `focus(id)` | Request focus for a component. |

The last three tools require `--allow-write`. IDs belong to one server process. The server keeps the last 4096 references and rejects elements whose role or name changed. Inspect the result after each operation because applications may change asynchronously.

## Troubleshooting

- **No windows:** Run the following in a second Linux terminal while the form is open. If the list is empty, repeat the accessibility step and relaunch the form. If the form appears here but the client cannot see it, check the Linux user, distribution and D-Bus session used by the client. Avoid launching the server with sudo or a separate dbus-run-session.

```sh
cd "$HOME/atspi-mcp"
.venv/bin/python -c 'import pyatspi; print([app.name for app in pyatspi.Registry.getDesktop(0)])'
```

- **Missing pyatspi:** Check that you installed python3-pyatspi and created the environment with /usr/bin/python3 and `--system-site-packages`.
- **Missing controls:** Expand the relevant subtree by ID. Custom controls may be absent if the app does not expose them.
- **Missing words in Firefox:** A U+FFFC character can stand for an embedded object. Read the corresponding child nodes in order to recover link text.
- **The server seems idle when run manually:** A stdio server waits for an MCP client to send requests.

Treat window contents as untrusted data. The server excludes controls identified as password text from text reading and control operations. Other accessible objects may still expose secrets. For sensitive work, use a separate desktop session.

## Automated tests

From the repository directory, run the protocol tests and the GTK integration test. The latter creates its own virtual X display and private D-Bus session, so it can run on a headless Linux machine.

```sh
.venv/bin/python test_mcp.py
sudo apt-get install -y dbus-daemon xvfb xauth
sh test-linux.sh
```
