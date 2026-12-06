"""Host firewall check + the commands that open a server's ports.

With Tailscale no router port-forwarding is needed, but a firewall on the
server itself (ufw / firewalld) can still block the game (TCP) or voice (UDP).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def detect() -> dict:
    """{'name': 'ufw'|'firewalld'|'', 'active': bool}"""
    if shutil.which("ufw") or Path("/usr/sbin/ufw").exists():
        try:
            conf = Path("/etc/ufw/ufw.conf").read_text(errors="replace")
            if "ENABLED=yes" in conf.replace(" ", ""):
                return {"name": "ufw", "active": True}
        except OSError:
            pass
    if shutil.which("firewall-cmd"):
        try:
            r = subprocess.run(["systemctl", "is-active", "firewalld"], capture_output=True,
                               text=True, timeout=5)
            if r.stdout.strip() == "active":
                return {"name": "firewalld", "active": True}
        except (OSError, subprocess.SubprocessError):
            pass
    return {"name": "", "active": False}


def server_ports(inst) -> list:
    """[(port, 'tcp'|'udp', what)] a server needs reachable."""
    from . import voice
    ports = [(inst.port, "tcp", "game")]
    for m in voice.summary(inst):
        ports.append((m["port"], "udp", m["name"]))
    seen, out = set(), []
    for p in ports:
        if (p[0], p[1]) not in seen:
            seen.add((p[0], p[1]))
            out.append(p)
    return out


def open_commands(fw: dict, ports: list) -> list:
    if fw.get("name") == "ufw":
        return [["sudo", "ufw", "allow", f"{p}/{proto}"] for p, proto, _ in ports]
    if fw.get("name") == "firewalld":
        cmds = [["sudo", "firewall-cmd", "--permanent", f"--add-port={p}/{proto}"]
                for p, proto, _ in ports]
        return cmds + [["sudo", "firewall-cmd", "--reload"]]
    return []


def run_open(inst, out=print) -> bool:
    """Interactive (asks for the sudo password in the terminal)."""
    fw = detect()
    ports = server_ports(inst)
    out(f"Ports needed by '{inst.name}':")
    for p, proto, what in ports:
        out(f"   {p}/{proto.upper():3}  ({what})")
    if not fw["active"]:
        out("\nNo active firewall (ufw/firewalld) found - nothing to open.")
        out("With Tailscale, no router port-forwarding is needed either.")
        return True
    ok = True
    out(f"\nOpening them in {fw['name']} (sudo may ask for your password):")
    for cmd in open_commands(fw, ports):
        out("$ " + " ".join(cmd))
        try:
            ok = subprocess.run(cmd).returncode == 0 and ok
        except OSError as e:
            out(f"  failed: {e}")
            ok = False
    out("\nDone." if ok else "\nSome commands failed (see above).")
    return ok
