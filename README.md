# AT-SPI MCP

Control Linux desktop applications through their accessibility trees. This Python MCP server uses pyatspi and communicates over stdio. It exposes read-only tools by default.

## Try the demo

Use Python 3.10 or later. The demo runs on Linux and Windows without a desktop session. It uses an in-memory form and has no access to real windows.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python test_mcp.py
```

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`. Configure your MCP client as shown below with both `--demo` and `--allow-write`. Then ask your model to complete this task.

> Find the AT-SPI Lab window. Enter "Hello, world!" in Message, activate Apply, and verify that the Waiting label now reads "Hello, world!".

## Use a Linux desktop

On Ubuntu 24.04 or Debian 12, create a fresh virtual environment with access to the system Python bindings.

```sh
sudo apt-get update
sudo apt-get install -y python3-venv python3-pyatspi at-spi2-core
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run the server as the same user and in the same graphical session as your applications. Under WSL, the server can see Linux applications on the same accessibility bus. Native Windows applications are outside its scope.

## Configure an MCP client

Replace both paths with absolute paths on your machine.

```json
{
  "mcpServers": {
    "atspi": {
      "command": "/home/user/atspi-mcp/.venv/bin/python",
      "args": ["/home/user/atspi-mcp/server.py", "--demo", "--allow-write"]
    }
  }
}
```

Remove `--demo` to connect to the real desktop. Remove `--allow-write` to restrict the server to inspection. The server opens no network port.

## Tools

| Tool | Purpose |
| --- | --- |
| list_windows() | List up to 128 top-level objects exported by applications. |
| inspect_tree(id, depth=5, limit=80, offset=0) | Read roles, names, states, actions and parent IDs. Continue at a node using its ID and next_offset. |
| read_text(id, start=0, length=2000) | Read a range of text using character offsets. |
| perform_action(id, action) | Invoke an exact action name advertised by the element, such as click. |
| set_text(id, text) | Replace the entire contents of an editable field. |
| focus(id) | Request focus for a component. |

The last three tools require `--allow-write`. IDs are local to the server process. The server retains the last 4096 references and rejects elements whose role or name has changed. Inspect the result after each operation because applications may change asynchronously.

## Privacy and limitations

Only connect trusted clients. Desktop content may contain sensitive information or malicious instructions. The server excludes controls identified as password text from text reading and control operations. Other accessible objects may still expose secrets. Write access allows actions across the accessible session, including sending messages and deleting data. Use a separate session for experiments.

If no windows appear, check the D-Bus session and application accessibility settings. Custom controls that do not expose accessible objects may be missing from the tree.

## GTK integration test

After installing the Linux dependencies, run the following commands.

```sh
sudo apt-get install -y gir1.2-gtk-3.0 dbus-daemon xvfb xauth
sh test-linux.sh
```

The test launches a GTK 3 form on Xvfb with a private D-Bus session. The official MCP client starts the server as a subprocess and exercises the tools over stdio. To check a specific Wayland desktop, run `.venv/bin/python form.py` in that session and repeat the demo task with a client configured without `--demo`.
