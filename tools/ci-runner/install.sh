#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Build the runner image, install it as a systemd user service and start it.
# Usage: install.sh OWNER/REPO /absolute/path/to/gamefiles
set -eu
REPO=${1:?usage: install.sh OWNER/REPO /absolute/path/to/gamefiles}
GAMEFILES=$(readlink -f "${2:?usage: install.sh OWNER/REPO /absolute/path/to/gamefiles}")
HERE=$(dirname "$(readlink -f "$0")")
STATE=${XDG_DATA_HOME:-$HOME/.local/share}/dn3d-runner
UNIT=${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/dn3d-runner.service

[ -d "$GAMEFILES" ] || { echo "no such directory: $GAMEFILES" >&2; exit 1; }
podman build --tag dn3d-runner "$HERE"

# The service runs a private copy, so editing the repository cannot change what runs on the host.
mkdir -p "$STATE" "$(dirname "$UNIT")"
install -m 755 "$HERE/run-runner.sh" "$STATE/run-runner.sh"
cat > "$UNIT" <<EOF
[Unit]
Description=Throwaway GitHub Actions runner with the original game files (read-only)

[Service]
Environment=DN3D_REPO=$REPO
Environment=DN3D_GAMEFILES=$GAMEFILES
ExecStart=$STATE/run-runner.sh
ExecStopPost=-/usr/bin/podman rm --force --ignore dn3d-runner
Restart=always
RestartSec=30

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now dn3d-runner.service
echo "started; check with: systemctl --user status dn3d-runner"
