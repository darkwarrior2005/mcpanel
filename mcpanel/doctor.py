"""`mcpanel check`: verify the installation and bring existing servers up to date.

Used by update.sh after every update. Exit code 0 = everything works.
"""
from __future__ import annotations

import importlib
import traceback

MODULES = ["paths", "net", "props", "instances", "control", "runner", "daemon", "voice",
           "firewall", "moddeps", "modrinth", "curseforge", "loaders", "provision", "backups",
           "players", "tailscale", "javamgr", "mcversions", "importer", "cli", "tui"]


def run(fix: bool = True, out=print) -> int:
    fatal = 0
    from . import __version__
    out(f"MCPanel {__version__}")
    for m in MODULES:
        try:
            importlib.import_module(f"mcpanel.{m}")
        except Exception as e:
            fatal += 1
            out(f"  FAIL  module {m}: {type(e).__name__}: {e}")
            if fatal == 1:
                out("".join(traceback.format_exception_only(type(e), e)).rstrip())
    if fatal:
        return fatal
    out("  ok    program files load")

    from . import control, instances, paths, voice
    from .runner import preview_command
    paths.ensure_dirs()
    insts = instances.list_instances()
    out(f"  ok    {len(insts)} server(s) in {paths.HOME}")
    ports: dict = {}
    for inst in insts:
        try:
            running = control.is_running(inst)
            tag = "running" if running else "stopped"
            ports.setdefault(inst.port, []).append(inst.name)
            preview_command(inst)
            vlist = voice.detect(inst.server_dir)
            if vlist and not running and fix:
                for name, old, new in voice.ensure_ports(inst):
                    out(f"  fixed {inst.name}: {name} voice port {old} -> {new}")
            vinfo = ", ".join(f"{m['name']} UDP {m['port']}" for m in voice.summary(inst))
            out(f"  ok    {inst.name} ({tag}, game port {inst.port}"
                + (f", voice: {vinfo}" if vinfo else "") + ")")
        except Exception as e:
            out(f"  WARN  {inst.name}: {type(e).__name__}: {e}")
    for port, names in ports.items():
        if len(names) > 1:
            out(f"  WARN  game port {port} is used by several servers: {', '.join(names)} "
                "- change one in Settings")
    out("  ok    background service running" if control.daemon_running()
        else "  info  background service not running (servers won't auto-start on boot)")
    return 0
