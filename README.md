# self-hosted-privacy-stack

Idempotent privacy hardening for a Raspberry Pi or Ubuntu box: Pi-hole + WireGuard + Unbound + UFW in one reversible script.

## Run
```
sudo python3 privacy_stack.py --dry     # see what it does
sudo python3 privacy_stack.py           # apply
```

## What it does
- Installs Pi-hole, WireGuard, Unbound, UFW if missing
- UFW baseline: allow 22/51820/80/443, deny incoming else
- Writes a WireGuard server template **only if none exists** (never clobbers yours)
- Points Pi-hole DNS at local Unbound (no upstream DNS leak)
- Every mutating step echoed before it runs; fully reversible (notes printed at end)

## Safety
- Requires root. Never touches an existing `/etc/wireguard/wg0.conf`.
- Stdlib Python + apt only. No pip.

## ☕ Support
Free and open. If it saved you a weekend: https://www.paypal.com/paypalme/ddotson321
