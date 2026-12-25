#!/bin/sh
# Turns dist/Hush into dist/Hush-linux-amd64.deb. Run on Ubuntu 22.04, so older systems can use it too.
set -e
version=$(python -c "import hush; print(hush.__version__)")
root=$(mktemp -d)
mkdir -p "$root/DEBIAN" "$root/opt" "$root/usr/bin" "$root/usr/share/applications" "$root/usr/share/icons/hicolor/scalable/apps"
cp -R dist/Hush "$root/opt/hush"
ln -s /opt/hush/Hush "$root/usr/bin/hush"
cp assets/hush.svg "$root/usr/share/icons/hicolor/scalable/apps/hush.svg"
cat > "$root/usr/share/applications/hush.desktop" <<END
[Desktop Entry]
Type=Application
Name=Hush
Comment=Record, transcribe and summarise meetings on this computer
Comment[id]=Rekam, transkripsikan, dan rangkum rapat di komputer ini
Exec=/opt/hush/Hush %u
MimeType=x-scheme-handler/hush;
Icon=hush
Categories=Office;AudioVideo;
StartupWMClass=Hush
END
cat > "$root/DEBIAN/control" <<END
Package: hush
Version: $version
Architecture: amd64
Maintainer: gege010 <160981332+gege010@users.noreply.github.com>
Installed-Size: $(du -sk "$root/opt" | cut -f1)
Depends: pulseaudio-utils, libegl1, libgl1, libxcb-cursor0, libxkbcommon-x11-0, libvulkan1, libgomp1, libdbus-1-3, libva2, libva-drm2, libva-x11-2, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1
Section: sound
Priority: optional
Homepage: https://github.com/gege010/hush
Description: Private meeting notes on your own computer
 Records your microphone and the call, transcribes, and writes notes with
 open models that run locally.
END
chmod -R u+rwX,go+rX,go-w "$root"
dpkg-deb --root-owner-group -Zxz --build "$root" dist/Hush-linux-amd64.deb
rm -rf "$root"
