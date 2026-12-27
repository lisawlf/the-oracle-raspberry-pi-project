#!/bin/bash
# On the Pi: choose whether The Oracle opens at power-on.   ./autostart.sh on | off
cd "$(dirname "$0")"
FILE="$HOME/.config/autostart/oracle.desktop"
if [ "${1:-on}" = "off" ]; then
  rm -f "$FILE"
  echo "The Oracle no longer starts at power-on"
else
  mkdir -p "$(dirname "$FILE")"
  printf '[Desktop Entry]\nType=Application\nName=The Oracle\nExec="%s"\n' "$PWD/run.sh" > "$FILE"
  echo "The Oracle now starts at power-on"
fi
