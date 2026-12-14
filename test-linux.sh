#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset AT_SPI_BUS_ADDRESS NO_AT_BRIDGE WAYLAND_DISPLAY
export TEST_GTK=1 GDK_BACKEND=x11 GTK_MODULES=gail:atk-bridge
exec xvfb-run -a dbus-run-session -- .venv/bin/python test_mcp.py
