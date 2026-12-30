#!/usr/bin/env sh
# Ubuntu/Debian laptop: allow 80/443 from the local subnet only (edit the subnet).
SUBNET="${1:-192.168.1.0/24}"
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from "$SUBNET" to any port 443 proto tcp
sudo ufw allow from "$SUBNET" to any port 80 proto tcp
sudo ufw enable
sudo ufw status verbose
