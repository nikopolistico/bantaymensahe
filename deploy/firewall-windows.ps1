# Run in PowerShell as Administrator. Opens HTTPS (443) and HTTP (80, redirect only)
# to the local Wi-Fi network only. The app (8000) and database (5432) stay closed.
New-NetFirewallRule -DisplayName "BantayMensahe HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -RemoteAddress LocalSubnet -Profile Private -Action Allow
New-NetFirewallRule -DisplayName "BantayMensahe HTTP redirect" -Direction Inbound -Protocol TCP -LocalPort 80 -RemoteAddress LocalSubnet -Profile Private -Action Allow
# Explicit block, so another program on the laptop (e.g. a local PostgreSQL install) cannot open these to the network.
New-NetFirewallRule -DisplayName "BantayMensahe block app and database" -Direction Inbound -Protocol TCP -LocalPort 8000,5432 -Action Block
Get-NetFirewallRule -DisplayName "BantayMensahe*" | Format-Table DisplayName, Enabled, Direction, Action
