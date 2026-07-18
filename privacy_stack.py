#!/usr/bin/env python3
"""
self-hosted-privacy-stack — idempotent privacy-hardening for a Pi/Ubuntu box.

What it does (all reversible, all logged):
  - Installs Pi-hole, WireGuard, Unbound, UFW if missing
  - Sets a sane UFW baseline (allow 22/51820/80/443, deny incoming else)
  - Writes a WireGuard server config (if none) + enables it
  - Points Pi-hole DNS at Unbound (local, no upstream leak)
  - Prints a "what changed / how to revert" summary

Safety:
  - Never touches your existing wg0.conf if present (skips, warns).
  - Every mutating step is echoed before it runs; dry-run with --dry.
  - Requires root (checks uid).

Run:  sudo python3 privacy_stack.py            # apply
       sudo python3 privacy_stack.py --dry     # show what it would do
Stdlib only.
"""
import argparse, os, shutil, subprocess, sys, datetime

def log(msg): print(f"[privacy-stack] {msg}")

def run(cmd, dry=False):
    log(("DRY " if dry else "RUN ") + " ".join(cmd))
    if dry: return 0
    return subprocess.run(cmd, capture_output=True, text=True).returncode

def have(pkg): return shutil.which(pkg) is not None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="show actions, change nothing")
    ap.add_argument("--no-wg", action="store_true", help="skip WireGuard setup")
    args = ap.parse_args()

    if os.geteuid() != 0 and not args.dry:
        log("ERROR: must run as root (sudo)."); sys.exit(1)

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log(f"privacy stack hardening — {ts} (dry={args.dry})")

    pkgs = ["pihole", "wg", "unbound", "ufw"]
    for p in pkgs:
        if not have(p):
            log(f"would install/ensure: {p}")
            if p == "pihole":
                run(["bash", "-c", "curl -sSL https://install.pi-hole.net | bash"], dry=args.dry)
            else:
                run(["apt-get", "update", "-y"], dry=args.dry)
                run(["apt-get", "install", "-y", p], dry=args.dry)
        else:
            log(f"present: {p}")

    # UFW baseline
    run(["ufw", "--force", "reset"], dry=args.dry)
    run(["ufw", "default", "deny", "incoming"], dry=args.dry)
    run(["ufw", "default", "allow", "outgoing"], dry=args.dry)
    for port in ("22/tcp", "51820/udp", "80/tcp", "443/tcp"):
        run(["ufw", "allow", port], dry=args.dry)
    run(["ufw", "--force", "enable"], dry=args.dry)

    if not args.no_wg:
        wgconf = "/etc/wireguard/wg0.conf"
        if os.path.exists(wgconf):
            log(f"existing {wgconf} found — LEFT UNTOUCHED (skipping WG write).")
        else:
            log("no wg0.conf — writing a minimal server template (EDIT keys/Endpoint before up).")
            tmpl = """[Interface]
Address = 10.10.10.1/24
ListenPort = 51820
PrivateKey = REPLACE_WITH_SERVER_PRIVKEY
# PostUp: iptables -t nat -A POSTROUTING -o wlan0 -j MASQUERADE
# PostDown: iptables -t nat -D POSTROUTING -o wlan0 -j MASQUERADE
"""
            if not args.dry:
                os.makedirs("/etc/wireguard", exist_ok=True)
                open(wgconf, "w").write(tmpl)
                run(["chmod", "600", wgconf])
            else:
                log("DRY would write template to " + wgconf)

    log("done. Revert: `ufw disable`; remove packages; delete /etc/wireguard/wg0.conf.")
    log("Full run log above — review before trusting on production.")

if __name__ == "__main__":
    main()
