#!/usr/bin/env sh
# Creates a self-signed certificate for the laptop's LAN IP address.
# Usage: sh deploy/make-cert.sh 192.168.1.10
IP="${1:?give the laptop's LAN IP, e.g. 192.168.1.10}"
cd "$(dirname "$0")/certs" || exit 1
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout bantaymensahe.key -out bantaymensahe.crt \
  -subj "/CN=BantayMensahe" -addext "subjectAltName=IP:${IP},DNS:localhost"
echo "Certificate created for ${IP}"
