"""Probe: inspect a server pack zip (README, scripts, configs mentioning a keyword)."""
import os, zipfile
from pathlib import Path
from mcpanel import net, paths
OUT = Path(os.environ.get("REPORT_DIR", "probe")).resolve(); OUT.mkdir(parents=True, exist_ok=True)
paths.ensure_dirs()
L = []
def log(m): print(m, flush=True); L.append(str(m))
src = os.environ["PROBE_SOURCE"]; kw = os.environ.get("PROBE_FIND", "horror")
zp = paths.CACHE_DIR / "pack.zip"; net.download(src, zp)
z = zipfile.ZipFile(zp); names = z.namelist()
root = names[0].split("/")[0] + "/" if all(n.startswith(names[0].split("/")[0] + "/") for n in names) else ""
def rd(n): return z.read(n).decode("utf-8", "replace")
for n in names:
    b = n[len(root):]
    if b in ("READ_ME.txt", "variables.txt", "start.sh") or b.lower().startswith("readme"):
        log(f"\n===== {b} =====\n" + rd(n)[:4000])
mods = sorted(n[len(root):] for n in names if n[len(root):].startswith("mods/") and n.endswith(".jar"))
log(f"\n===== {len(mods)} mods; containing {kw!r}: " + str([m for m in mods if kw in m.lower()]))
hits = []
for n in names:
    if n.endswith((".json", ".json5", ".toml", ".txt", ".cfg", ".js", ".properties", ".snbt")) and "/mods/" not in n:
        try:
            t = rd(n)
        except Exception:
            continue
        if kw in t.lower():
            hits.append(n[len(root):])
log(f"\n===== config files mentioning {kw!r}: {hits[:40]}")
for n in names:
    if n.endswith("block_swap.json5"):
        t = rd(n)
        i = t.lower().find(kw)
        log(f"\n===== {n[len(root):]} around {kw!r} (file {len(t)} chars) =====\n" + t[max(0, i - 1500): i + 800])
(OUT / "probe.md").write_text("\n".join(L))
