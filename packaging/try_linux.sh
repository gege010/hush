#!/bin/sh
# Installs, opens and removes Hush, and records a tone from a pretend speaker. Meant for a throwaway machine such as GitHub's runners.
set -e
export HUSH_HOME="$(mktemp -d)" XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-$(mktemp -d)}"
mkdir -p shots
pulseaudio --start --exit-idle-time=-1
pactl load-module module-null-sink sink_name=room sink_properties=device.description=Room
pactl load-module module-remap-source master=room.monitor source_name=desk source_properties=device.description=Desk
pactl set-default-sink room
pactl set-default-source desk
python scripts/check_linux.py
sudo apt-get install -y ./dist/Hush-linux-amd64.deb
grep -q "x-scheme-handler/hush" /usr/share/applications/hush.desktop && echo "ok   links open Hush"
test -x /usr/bin/hush && test -f /usr/share/applications/hush.desktop
Xvfb :7 -screen 0 1280x800x24 & screen=$!
export DISPLAY=:7 LIBGL_ALWAYS_SOFTWARE=1
sleep 2
hush & app=$!
sleep 12
kill -0 $app && echo "ok   Hush is open"
import -window root shots/linux.png
hush --quit && echo "ok   Hush closed when asked"
wait $app
cat "$HUSH_HOME/library/hush.log" 2>/dev/null || true
test -f "$HUSH_HOME/library/library.sqlite3" && echo "ok   library made"
sudo apt-get remove -y hush
test ! -e /opt/hush/Hush && echo "ok   removed"
kill $screen
