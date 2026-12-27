#!/bin/bash
# Run once on the Pi:  bash install.sh
set -e
cd "$(dirname "$0")"
echo "== Installing packages (takes a few minutes) =="
sudo apt-get update
sudo apt-get install -y python3-picamera2 python3-pygame python3-pil python3-numpy
echo "== Allowing this user to print =="
sudo usermod -aG lp,dialout "$USER"
echo "== Keeping the screen on =="
sudo raspi-config nonint do_blanking 1 || true
chmod +x ./*.sh
./autostart.sh on
echo
echo "Done. Restart with:  sudo reboot"
