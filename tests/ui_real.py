"""Real click-through test with the real internet (run on GitHub Actions).

A person's journey, only with clicks and typing:
  New server -> Plain loader (Fabric 1.21.1) -> Create
  Mods tab -> search "simple voice chat" -> Install mod
  Settings -> voice port appears -> change it
  Start -> voice chat listening on that port -> Stop (world saved)
  New server wizard: Modrinth search + versions, CurseForge without key
"""
import asyncio
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("MCPANEL_HOME", str(Path.home() / "mcpanel-ui-test"))
REPORT = Path(os.environ.get("REPORT_DIR", "report")).resolve()
REPORT.mkdir(parents=True, exist_ok=True)

from mcpanel import control, instances, paths, voice  # noqa: E402
from mcpanel.tui import MCPanelApp  # noqa: E402

R = []
T0 = time.time()


def ok(name, cond, info=""):
    R.append((name, bool(cond), str(info)))
    print(f"[{time.time() - T0:5.0f}s] " + ("PASS " if cond else "FAIL ") + name
          + (f"  [{info}]" if info else ""), flush=True)
    return bool(cond)


async def visible(pilot, app, sel, timeout=5.0):
    end = time.time() + timeout
    while True:
        w = app.screen.query_one(sel)
        r = w.region
        if r.width > 0 and r.height > 0 and r.y >= 1 and r.bottom <= app.screen.size.height:
            try:
                under, _ = app.screen.get_widget_at(r.x + r.width // 2, r.y + r.height // 2)
            except Exception:
                under = None
            if under is not None and (under is w or w in under.ancestors_with_self):
                return w
        w.scroll_visible(animate=False)
        await pilot.pause(0.1)
        if time.time() > end:
            raise AssertionError(f"{sel} never became clickable (region {r})")


async def click(pilot, app, sel):
    await visible(pilot, app, sel)
    await pilot.click(sel)
    await pilot.pause(0.4)


async def typein(pilot, app, sel, text):
    w = await visible(pilot, app, sel)
    await pilot.click(sel)
    w.value = ""
    await pilot.press(*text)
    await pilot.pause(1.6)
    return w


async def wait_until(pilot, cond, timeout, step=1.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        await pilot.pause(step)
    return cond()


async def finish_install_screen(pilot, app, timeout):
    done = await wait_until(pilot, lambda: type(app.screen).__name__ == "InstallScreen"
                            and not app.screen.query_one("#install-close").disabled, timeout, 2)
    label = str(app.screen.query_one("#install-close").label) if done else "?"
    log_lines = [str(l.text) for l in app.screen.query_one("#install-log").lines][-15:] if done else []
    await click(pilot, app, "#install-close")
    return done and "Done" in label, label, log_lines


async def main():
    app = MCPanelApp()
    async with app.run_test(size=(160, 46), notifications=True) as pilot:
        await pilot.pause(2)
        # ---------- create a server through the wizard
        await click(pilot, app, "#btn-new")
        ok("New server button opens the wizard", type(app.screen).__name__ == "NewServerScreen")
        await click(pilot, app, "#ns-tabs Tab#--content-tab-ns-basic")
        await typein(pilot, app, "#ns-name", "UI Voice Test")
        await typein(pilot, app, "#b-mc", "1.21.1")
        await click(pilot, app, "#ns-eula")
        await click(pilot, app, "#b-install")
        ok("Create server button starts the install", type(app.screen).__name__ == "InstallScreen")
        good, label, lines = await finish_install_screen(pilot, app, 900)
        ok("Install finishes and Done goes back to the panel", good, label if good else lines)
        await pilot.pause(2)
        inst = next((i for i in instances.list_instances() if i.name == "UI Voice Test"), None)
        if not ok("New server is selected in the panel", inst and app.current_id == inst.id):
            return
        # ---------- add Simple Voice Chat from the Mods tab
        await click(pilot, app, "#tabs Tab#--content-tab-tab-settings")
        ok("No voice section before a voice mod is installed",
           not app.query_one("#voice-section").display)
        await click(pilot, app, "#tabs Tab#--content-tab-tab-mods")
        await typein(pilot, app, "#mods-add-q", "simple voice chat")
        await click(pilot, app, "#mods-search")
        sel = app.query_one("#mods-add-pick")
        found = await wait_until(pilot, lambda: isinstance(sel.value, str), 60)
        hit = getattr(app, "_mod_hits", {}).get(sel.value, {}) if found else {}
        ok("Mods > Search finds Simple Voice Chat", "voice" in hit.get("title", "").lower(),
           hit.get("title"))
        await click(pilot, app, "#mods-add")
        good, label, lines = await finish_install_screen(pilot, app, 300)
        ok("Mods > Install mod downloads it (+ dependencies)", good, lines[-4:])
        await pilot.pause(1)
        jars = [p.name for p in (inst.server_dir / "mods").glob("*.jar")]
        ok("Voice chat jar is in the mods folder", any("voicechat" in j for j in jars), jars)
        # ---------- voice section + port change in Settings
        await click(pilot, app, "#tabs Tab#--content-tab-tab-settings")
        await pilot.pause(1)
        ok("Voice chat section appears in Settings", app.query_one("#voice-section").display
           and app.query_one("#voice-row-voicechat").display)
        await typein(pilot, app, "#voice-voicechat", "24490")
        ok("Typing a voice port saves it to the mod config",
           voice.get_port(inst.server_dir, "voicechat") == 24490,
           voice.svc_file(inst.server_dir).read_text().strip()[-40:]
           if voice.svc_file(inst.server_dir).exists() else "no config file")
        ok("Firewall info lists the voice port", "24490 UDP" in str(app.query_one("#fw-info").render()))
        # ---------- start with the button, voice must listen on the new port
        app.query_one("#settings-scroll").scroll_home(animate=False)
        await click(pilot, app, "#tabs Tab#--content-tab-tab-console")
        await click(pilot, app, "#btn-start")
        running = await wait_until(pilot, lambda: control.read_status(inst).get("state") == "running", 400, 2)
        ok("Start button starts the server", running, control.read_status(inst).get("state"))
        listening = await wait_until(
            pilot, lambda: any(v.get("port") == 24490 and v.get("listening")
                               for v in control.read_status(inst).get("voice") or []), 120, 2)
        ok("Voice chat is listening on UDP 24490", listening and voice.udp_listening(24490),
           control.read_status(inst).get("voice"))
        await pilot.pause(3)
        header = str(app.query_one("#title").render())
        ok("Header shows 'Voice chat ... UDP 24490 listening'", "UDP 24490 listening" in header,
           header.splitlines()[-2:] if header else "")
        app.save_screenshot(str(REPORT / "ui-voice-running.svg"))
        await click(pilot, app, "#tabs Tab#--content-tab-tab-settings")
        await pilot.pause(1)
        app.save_screenshot(str(REPORT / "ui-voice-settings.svg"))
        await click(pilot, app, "#btn-stop")
        stopped = await wait_until(pilot, lambda: not control.is_running(inst), 240, 2)
        ok("Stop button stops the server cleanly", stopped
           and control.read_status(inst).get("exit_code") == 0)
        # ---------- wizard: Modrinth + CurseForge buttons
        await click(pilot, app, "#btn-new")
        await click(pilot, app, "#ns-tabs Tab#--content-tab-ns-mr")
        await typein(pilot, app, "#mr-q", "cobbleverse")
        await click(pilot, app, "#mr-search")
        table = app.screen.query_one("#mr-results")
        got = await wait_until(pilot, lambda: table.row_count > 0, 60)
        ok("Wizard > Modrinth search shows results", got, table.row_count)
        if got:
            await visible(pilot, app, "#mr-results")
            await pilot.click("#mr-results", offset=(4, 1))
            vsel = app.screen.query_one("#mr-version")
            gotv = await wait_until(pilot, lambda: isinstance(vsel.value, str), 60)
            ok("Wizard > clicking a modpack loads its versions", gotv)
        await click(pilot, app, "#ns-tabs Tab#--content-tab-ns-cf")
        app.screen.query_one("#cf-key").value = ""
        await click(pilot, app, "#cf-search")
        await pilot.pause(0.5)
        msgs = [str(n.message) for n in app._notifications]
        ok("Wizard > CurseForge search without a key explains what's needed",
           any("API key" in m for m in msgs), msgs[-1:])
        await pilot.press("escape")
        await pilot.pause(0.5)
        ok("Escape leaves the wizard", type(app.screen).__name__ == "Screen")


def report():
    passed = sum(1 for _, g, _ in R if g)
    lines = ["", f"## Real click-through (UI) - {passed}/{len(R)} passed", "",
             "| | Step | Details |", "|---|---|---|"]
    for name, g, info in R:
        lines.append(f"| {'✅' if g else '❌'} | {name} | {info.replace('|', '/')[:200]} |")
    text = "\n".join(lines) + "\n"
    (REPORT / "UI-REAL.md").write_text(text)
    rep = REPORT / "REPORT.md"
    with open(rep, "a") as f:
        f.write(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text)
    print(text)
    return passed == len(R) and R


if __name__ == "__main__":
    paths.ensure_dirs()
    try:
        asyncio.run(main())
    except Exception as e:
        import traceback
        traceback.print_exc()
        ok("UI test ran to the end", False, f"{type(e).__name__}: {e}")
    for i in instances.list_instances():
        if control.is_running(i):
            control.kill(i)
    sys.exit(0 if report() else 1)
