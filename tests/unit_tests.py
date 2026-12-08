"""Fast offline tests for the modpack-install logic (no internet, a few seconds).

    python tests/unit_tests.py
"""
import io
import json
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="mcpanel-unit-"))
os.environ["MCPANEL_HOME"] = str(TMP / "home")

from mcpanel import control, importer, instances, moddeps, modrinth, paths  # noqa: E402
from mcpanel.runner import summarize_crash  # noqa: E402

R = []


def ok(name, cond, info=""):
    R.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info and not cond else ""), flush=True)


def jar(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return path


paths.ensure_dirs()
J = TMP / "jars"
J.mkdir()

# ---------------- mod metadata
forge_toml = '''modLoader="javafml"
[[mods]] #mandatory
modId="blockswap"
[[dependencies.blockswap]]
    modId="forge"
    mandatory=true
[[dependencies.blockswap]]
    modId="horror_element_mod"
    mandatory=true # needs it
    side="BOTH"
[[dependencies.blockswap]]
    modId="jei"
    mandatory=false
[[dependencies.blockswap]]
    modId="oculus"
    mandatory=true
    side="CLIENT"
'''
a = jar(J / "blockswap.jar", {"META-INF/mods.toml": forge_toml})
ok("Forge: mod id read despite comments", moddeps.mod_ids(a) == {"blockswap"}, moddeps.mod_ids(a))
ok("Forge: only required, non-client deps", moddeps.mod_meta(a, "forge")["deps"] == {"horror_element_mod"},
   moddeps.mod_meta(a, "forge"))
neo = jar(J / "neo.jar", {"META-INF/neoforge.mods.toml": '[[mods]]\nmodId = "plasmovoice"\n'
                          '[[dependencies.plasmovoice]]\nmodId="kotlinforforge"\ntype="required"\n'})
ok("NeoForge: type=required dependency", moddeps.mod_meta(neo, "forge")["deps"] == {"kotlinforforge"})
sq = jar(J / "sq.jar", {"META-INF/mods.toml": "[[ mods ]]\n  modId = 'cupboard' # id\n"})
ok("Forge: single quotes / spaced table header", moddeps.mod_ids(sq) == {"cupboard"})
content = jar(J / "horror.jar", {"META-INF/mods.toml": '[[mods]]\nmodId="horror_element_mod"\n',
                                 "assets/horror_element_mod/blockstates/atmosphere_block.json": "{}"})
ok("mod that adds blocks is detected as content", moddeps.adds_content(content))
client = jar(J / "shader.jar", {"META-INF/mods.toml": '[[mods]]\nmodId="oculus"\n',
                                "assets/oculus/lang/en_us.json": "{}",
                                "assets/minecraft/shaders/core/x.json": "{}"})
ok("client-only mod is not content", not moddeps.adds_content(client))
fab = jar(J / "fab.jar", {"fabric.mod.json": json.dumps({"id": "c2me", "depends": {"java": ">=21"},
                                                        "jars": [{"file": "META-INF/jars/n.jar"}]}),
                          "META-INF/jars/n.jar": io.BytesIO().getvalue() or b""})
ok("Fabric: java requirement", moddeps.jar_info(fab)["java"] == 21)

# ---------------- Modrinth CDN url + variables.txt
m = modrinth.CDN_RE.match("https://cdn.modrinth.com/data/40FYwb4z/versions/mRry0DgY/caelus-forge-3.2.0%2B1.20.1.jar")
ok("Modrinth CDN url parsed", m and m.group(2) == "mRry0DgY")
ok("non-Modrinth url not parsed", not modrinth.CDN_RE.match("https://github.com/a/b/releases/x.jar"))
v = TMP / "pack"
v.mkdir()
(v / "variables.txt").write_text('# x\nMINECRAFT_VERSION=1.20.1\nMODLOADER=Forge\nMODLOADER_VERSION=47.4.8\n'
                                 'JAVA_ARGS="-Xmx4G -Xms4G"\n')
ok("server pack loader read from variables.txt", importer.pack_loader(v) == ("forge", "47.4.8", "1.20.1"),
   importer.pack_loader(v))

# ---------------- crash report summary
crash = """---- Minecraft Crash Report ----
Description: Mod loading error has occurred

-- MOD horror_element_mod --
Details:
\tMod File: /x/horror.jar
\tFailure message: Horror Element Mod (horror_element_mod) has failed to load correctly
\t\tjava.lang.NoClassDefFoundError: software/bernie/geckolib/GeoAnimatable
\tMod Version: 1.6.3
-- MOD blockswap --
Details:
\tFailure message: Block Swap (blockswap) encountered an error during the common_setup event phase
\t\t"horror_element_mod:atmosphere_block" is not a valid id
-- System Details --
"""
s = summarize_crash(crash)
ok("crash summary lists every failing mod", len([x for x in s if x.startswith("Mod '")]) == 2, s)
ok("crash summary keeps the reason", any("geckolib" in x for x in s), s)

# ---------------- a server that crashes and then hangs (like Forge) is detected and stopped
hang = TMP / "hang_server.py"
hang.write_text('''import pathlib, time
d = pathlib.Path("crash-reports"); d.mkdir(exist_ok=True)
(d / "crash-x-fml.txt").write_text(%r)
print("[main/FATAL]: Mod Loading has failed", flush=True)
time.sleep(3600)
''' % crash)
i = instances.Instance(id="hang", name="Hang", loader="forge", mc_version="1.20.1", java_path=sys.executable,
                       launch_mode="script", launch_target="start.sh")
for d in (i.server_dir, i.logs_dir, i.backups_dir):
    d.mkdir(parents=True)
(i.server_dir / "start.sh").write_text(f"exec {sys.executable} {hang}\n")
i.accept_eula()
i.save()
t = time.time()
control.start(i)
while time.time() - t < 90 and control.read_status(i)["state"] not in ("crashed", "stopped"):
    time.sleep(1)
st = control.read_status(i)
ok(f"crashed-then-hung server detected and stopped ({time.time() - t:.0f}s)",
   st["state"] == "crashed" and not control.is_running(i), st)
con = (i.logs_dir / "console.log").read_text()
ok("console explains which mods failed", "Mod 'horror_element_mod' failed" in con and "Mod 'blockswap' failed" in con)
ok("no pointless auto-restart after a mod-loading crash", st.get("restarts", 0) == 0 and "Not restarting" in con)
if control.is_running(i):
    control.kill(i)

passed = sum(1 for _, g in R if g)
print(f"\n{passed}/{len(R)} passed")
sys.exit(0 if passed == len(R) else 1)
