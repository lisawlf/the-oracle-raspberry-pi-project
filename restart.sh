#!/bin/bash
# On the Pi: start The Oracle now, or restart it after a change. Works over SSH too.
cd "$(dirname "$0")"
pkill -f "$PWD/[r]un.sh"; pkill -f "[p]ython3 oracle.py"
sleep 3
XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=wayland-0 setsid nohup "$PWD/run.sh" >/dev/null 2>&1 < /dev/null &
echo "The Oracle is starting"
