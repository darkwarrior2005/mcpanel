"""Voice chat mod support: detect the mod, read/write its UDP port, keep ports unique.

Supported:
* Simple Voice Chat  (mod id "voicechat")   config/voicechat/voicechat-server.properties
      port=24454 (default) | -1 = same number as the game port
* Plasmo Voice 2.x   (mod id "plasmovoice") config/plasmovoice/server/config.toml  [host] port = 0
      0 (default) = same number as the game port
  Plasmo Voice 1.x                          config/PlasmoVoice/server.yml   udp: port: 0
"""
from __future__ import annotations

import re
import socket
import time
from pathlib import Path

from . import moddeps, props

VOICE_MODS = {
    "voicechat": {"name": "Simple Voice Chat", "default": 24454, "same_as_game": -1},
    "plasmovoice": {"name": "Plasmo Voice", "default": 0, "same_as_game": 0},
}
FIRST_VOICE_PORT = 24454
_jar_cache: dict = {}
_detect_cache: dict = {}


# ------------------------------------------------------------------ detection
def jar_mod_ids(path: Path) -> set:
    try:
        st = path.stat()
    except OSError:
        return set()
    key = (str(path), st.st_mtime, st.st_size)
    if key in _jar_cache:
        return _jar_cache[key]
    ids = moddeps.mod_ids(path)
    _jar_cache[key] = ids
    return ids


def detect(sd) -> list:
    """Voice chat mods enabled in this server: [{'id','name','jar'}]."""
    mods = Path(sd) / "mods"
    if not mods.is_dir():
        return []
    jars = sorted(mods.glob("*.jar"))
    sig = tuple((p.name, p.stat().st_mtime, p.stat().st_size) for p in jars)
    cached = _detect_cache.get(str(mods))
    if cached and cached[0] == sig:
        return cached[1]
    found = []
    for p in jars:
        ids = jar_mod_ids(p)
        for vid, meta in VOICE_MODS.items():
            if vid in ids and vid not in {f["id"] for f in found}:
                found.append({"id": vid, "name": meta["name"], "jar": p.name})
    _detect_cache[str(mods)] = (sig, found)
    return found


# ------------------------------------------------------------------ config files
def svc_file(sd) -> Path:
    return Path(sd) / "config" / "voicechat" / "voicechat-server.properties"


def plasmo_file(sd) -> Path:
    """Plasmo Voice 2.x mod: config/plasmovoice/server/config.toml (checked in its source,
    ModVoiceServer.getConfigFolder). Falls back to the documented config/plasmovoice/config.toml
    only if that one exists and the real one doesn't."""
    real = Path(sd) / "config" / "plasmovoice" / "server" / "config.toml"
    documented = Path(sd) / "config" / "plasmovoice" / "config.toml"
    if not real.exists() and documented.exists():
        return documented
    return real


def plasmo_legacy_file(sd) -> Path:
    return Path(sd) / "config" / "PlasmoVoice" / "server.yml"


def _toml_host_port(text: str):
    section = ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("["):
            section = s
            continue
        if section == "[host]":
            m = re.match(r"port\s*=\s*(-?\d+)", s)
            if m:
                return int(m.group(1))
    return None


def _toml_set_host_port(text: str, port: int) -> str:
    lines = text.splitlines()
    out, section, done, host_idx = [], "", False, None
    for line in lines:
        s = line.strip()
        if s.startswith("["):
            if section == "[host]" and not done:
                out.append(f"port = {port}")
                done = True
            section = s
            if s == "[host]":
                host_idx = len(out)
            out.append(line)
            continue
        if section == "[host]" and not done and re.match(r"port\s*=", s):
            indent = line[:len(line) - len(line.lstrip())]
            out.append(f"{indent}port = {port}")
            done = True
            continue
        out.append(line)
    if not done:
        if host_idx is None and section != "[host]":
            out += ["", "[host]", 'ip = "0.0.0.0"']
        out.append(f"port = {port}")
    return "\n".join(out) + "\n"


def get_port(sd, vid: str):
    """Configured port, or None if the mod hasn't written its config yet."""
    sd = Path(sd)
    if vid == "voicechat":
        v = props.read_props(svc_file(sd)).get("port", "").strip()
        return int(v) if re.fullmatch(r"-?\d+", v) else None
    if vid == "plasmovoice":
        f = plasmo_file(sd)
        if f.exists():
            return _toml_host_port(f.read_text(errors="replace"))
        f = plasmo_legacy_file(sd)
        if f.exists():
            m = re.search(r"^\s*port:\s*(-?\d+)", f.read_text(errors="replace"), re.M)
            return int(m.group(1)) if m else None
    return None


def set_port(sd, vid: str, port: int) -> Path:
    sd = Path(sd)
    if vid == "voicechat":
        f = svc_file(sd)
        f.parent.mkdir(parents=True, exist_ok=True)
        props.write_props(f, {"port": str(port)})
        return f
    if vid == "plasmovoice":
        legacy = plasmo_legacy_file(sd)
        if legacy.exists() and not plasmo_file(sd).exists():
            txt = legacy.read_text(errors="replace")
            new, n = re.subn(r"^(\s*port:\s*)-?\d+", rf"\g<1>{port}", txt, count=1, flags=re.M)
            legacy.write_text(new if n else txt + f"\nudp:\n  ip: 0.0.0.0\n  port: {port}\n")
            return legacy
        f = plasmo_file(sd)
        f.parent.mkdir(parents=True, exist_ok=True)
        txt = f.read_text(errors="replace") if f.exists() else ""
        f.write_text(_toml_set_host_port(txt, port))
        return f
    raise ValueError(f"unknown voice mod {vid}")


def configured_port(sd, vid: str) -> int:
    p = get_port(sd, vid)
    return VOICE_MODS[vid]["default"] if p is None else p


def effective_port(inst, vid: str) -> int:
    p = configured_port(inst.server_dir, vid)
    return inst.port if p == VOICE_MODS[vid]["same_as_game"] else p


def summary(inst) -> list:
    """[{'id','name','jar','port','same_as_game'}] for the UI."""
    out = []
    for m in detect(inst.server_dir):
        port = effective_port(inst, m["id"])
        out.append({**m, "port": port, "same_as_game": port == inst.port})
    return out


# ------------------------------------------------------------------ ports
def udp_in_use(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def udp_listening(port: int) -> bool:
    """Is any process listening on this UDP port? (reads /proc/net/udp{,6})"""
    hexport = f":{port:04X}"
    for f in ("/proc/net/udp", "/proc/net/udp6"):
        try:
            for line in Path(f).read_text().splitlines()[1:]:
                parts = line.split()
                if len(parts) > 1 and parts[1].upper().endswith(hexport):
                    return True
        except OSError:
            continue
    return udp_in_use(port)


def ports_taken_by_others(inst) -> dict:
    """{port: 'description'} used by *other* servers (game TCP + voice UDP)."""
    from .instances import list_instances
    taken = {}
    for other in list_instances():
        if other.id == inst.id:
            continue
        taken[other.port] = f"game port of '{other.name}'"
        for m in detect(other.server_dir):
            if get_port(other.server_dir, m["id"]) is None:
                continue  # hasn't claimed a port yet
            taken[effective_port(other, m["id"])] = f"voice port of '{other.name}'"
    return taken


def validate_port(inst, vid: str, port: int):
    """Return an error message, or None if the port is fine."""
    meta = VOICE_MODS[vid]
    if port == meta["same_as_game"]:
        return None
    if not 1024 <= port <= 65535:
        return (f"{meta['name']} port must be 1024-65535 "
                f"(or {meta['same_as_game']} for 'same as the game port')")
    if vid == "voicechat" and port == inst.port:
        return ("Simple Voice Chat should not share the game port - pick another port "
                "(e.g. 24454)")
    clash = ports_taken_by_others(inst).get(port)
    if clash:
        return f"Port {port} is already the {clash}"
    return None


def next_free_port(inst, start: int = FIRST_VOICE_PORT) -> int:
    taken = ports_taken_by_others(inst)
    p = start
    while p in taken or p == inst.port or udp_in_use(p):
        p += 1
    return p


def ensure_ports(inst, log=lambda m: None) -> list:
    """Give each voice mod a usable port that no other server uses. Returns changes."""
    changes = []
    for m in detect(inst.server_dir):
        vid, meta = m["id"], VOICE_MODS[m["id"]]
        current = get_port(inst.server_dir, vid)
        if vid == "plasmovoice" and current in (None, 0):
            continue  # same number as this server's own game port -> already unique
        want = meta["default"] if current is None else current
        problem = current is None or (want != meta["same_as_game"]
                                      and validate_port(inst, vid, want) is not None)
        if problem:
            new = want if current is None and validate_port(inst, vid, want) is None \
                and not udp_in_use(want) else next_free_port(inst)
            set_port(inst.server_dir, vid, new)
            changes.append((meta["name"], current, new))
            log(f"{meta['name']}: voice port set to UDP {new}"
                + (f" (was {current})" if current is not None else ""))
    return changes


def wait_listening(inst, timeout: float = 30.0) -> list:
    """After the server started: which voice ports are actually listening."""
    result = []
    deadline = time.time() + timeout
    pending = summary(inst)
    while pending and time.time() < deadline:
        for m in list(pending):
            if udp_listening(m["port"]):
                result.append({**m, "listening": True})
                pending.remove(m)
        if pending:
            time.sleep(1)
    result += [{**m, "listening": False} for m in pending]
    return result
