# MCPanel cloud test - 79/79 checks passed
Runtime: 784s on runnervm5g69j

| | Check | Details |
|---|---|---|
| ✅ | Mojang version manifest reachable | latest release 26.4 |
| ✅ | Java requirement lookup | MC 26.4 -> Java 25 |
| ✅ | Fabric: created | MC 26.4, loader 0.20.1, Java 25 |
| ✅ | Fabric: Java auto-downloaded | /usr/lib/jvm/temurin-25-jdk-amd64/bin/java |
| ✅ | Cloud Fabric: starts and reaches 'Done' (18s) | state=running |
| ✅ | Fabric: answers multiplayer ping on its port | version=26.4 motd='MCPanel cloud test' max=7 |
| ✅ | Fabric: console commands work |  |
| ✅ | Fabric: make operator (live) | ops.json=['CloudTester'] |
| ✅ | Fabric: whitelist add (live) | whitelist.json=['CloudTester'] |
| ✅ | Fabric: world backup while running | 20261208-203300_world.zip, 25 files, 221 KB |
| ✅ | Fabric: restart | state=running |
| ✅ | Fabric: auto-restart after crash (java killed) | state=running |
| ✅ | Cloud Fabric: graceful stop (1s) | state=stopped exit=0 |
| ✅ | Cloud Fabric: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Fabric: op/ban while offline (file edit) | ops={'CloudTester': 4, 'OfflineAdmin': 2} bans=['Griefer'] |
| ✅ | Fabric: restore backup |  |
| ✅ | Cloud Fabric: starts and reaches 'Done' (10s) | state=running |
| ✅ | Fabric: offline op survives server start | ops={'OfflineAdmin': 2, 'CloudTester': 4} |
| ✅ | Cloud Fabric: graceful stop (1s) | state=stopped exit=0 |
| ✅ | Cloud Fabric: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Modrinth: search 'cobbleverse' | COBBLEVERSE - Pokemon Adventure [Cobblemon], Cam's CobbleVerse, MyM Cobbleverse, Cobblemon Adapted, cobblemon_omega |
| ✅ | Modrinth: Cobbleverse found |  |
| ✅ | Cobbleverse: installed 1.8.1 (27s) | 96 server mods incl. Cobblemon=True, MC 1.21.1, fabric 0.19.5, Java 21 |
| ✅ | Cobbleverse: starts and reaches 'Done' (70s) | state=running |
| ✅ | Cobbleverse: answers multiplayer ping | version=1.21.1 |
| ✅ | Cobbleverse: Cobblemon loaded on the server |  |
| ✅ | Cobbleverse: no crash reports |  |
| ✅ | Cobbleverse: voice chat detection | no voice chat mod in this pack |
| ✅ | Cobbleverse: world backup while running | 20261208-203542_world.zip 1 MB |
| ✅ | Cobbleverse: graceful stop (3s) | state=stopped exit=0 |
| ✅ | Cobbleverse: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | SVC: installed from Modrinth (+ required dependencies) | voicechat-fabric-1.21.1-2.6.22.jar |
| ✅ | SVC: detected as a voice chat mod |  |
| ✅ | SVC: got its own voice port | UDP 24454 |
| ✅ | Plasmo: installed from Modrinth (+ required dependencies) | plasmovoice-neoforge-1.21.1-2.1.17.jar |
| ✅ | Plasmo: detected as a voice chat mod |  |
| ✅ | Plasmo: default port = its own game port (UDP) | UDP 25568 |
| ✅ | Voice SVC: starts and reaches 'Done' (28s) | state=running |
| ✅ | Voice Plasmo: starts and reaches 'Done' (24s) | state=running |
| ✅ | SVC: voice listening on UDP 24454 (panel status + OS) |  |
| ✅ | Plasmo: voice listening on UDP 25568 (panel status + OS) |  |
| ✅ | Both voice servers run at the same time on different ports | 24454 and 25568 |
| ✅ | SVC: panel logs the voice port |  |
| ✅ | SVC: new port passes validation |  |
| ✅ | Plasmo: new port passes validation |  |
| ✅ | SVC: after port change, listening on UDP 24464 |  |
| ✅ | Plasmo: after port change, listening on UDP 24465 |  |
| ✅ | SVC: old port released |  |
| ✅ | Panel refuses giving SVC the Plasmo server's port | Port 24465 is already the voice port of 'Voice Plasmo' |
| ✅ | Voice SVC: graceful stop (1s) | state=stopped exit=0 |
| ✅ | Voice SVC: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Voice Plasmo: graceful stop (4s) | state=stopped exit=0 |
| ✅ | Voice Plasmo: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Fear Nightfall: imported (26s) | 248 mods, Forge 47.4.8, Java 17, argsfile |
| ✅ | Fear Nightfall: its proximity voice chat is detected | Simple Voice Chat UDP 24454 |
| ✅ | Fear Nightfall: starts and reaches 'Done' (150s) | state=running |
| ✅ | Fear Nightfall: answers multiplayer ping | version=1.20.1 |
| ✅ | Fear Nightfall: voice chat listening on UDP 24454 |  |
| ✅ | Fear Nightfall: no crash reports |  |
| ✅ | Fear Nightfall: world backup while running | 4 MB |
| ✅ | Fear Nightfall: graceful stop (3s) | state=stopped exit=0 |
| ✅ | Fear Nightfall: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Fear Nightfall found on Modrinth |  |
| ✅ | Fear Nightfall (Modrinth v1.0.11): installs (34s) | 5 files with outdated pack checksums verified via Modrinth |
| ✅ | Fear Nightfall (Modrinth): pack's crash detected quickly, not left 'starting' | state=crashed |
| ✅ | Fear Nightfall (Modrinth): console names the failing mods | Description: Mod loading error has occurred / Mod 'blockswap' failed: Block Swap (blockswap) encountered an error during the common_setup event phase / java.lang.IllegalArgumentException: Jankson file reading for "/home/runner/mcpanel/servers/fear-nightfall-mr/server/config/blockswap/block_swap.json5" failed du |
| ✅ | NeoForge: installed | 21.1.268, launch argsfile libraries/net/neoforged/neoforge/21.1.268/unix_args.txt |
| ✅ | Cloud NeoForge: starts and reaches 'Done' (24s) | state=running |
| ✅ | Cloud NeoForge: graceful stop (2s) | state=stopped exit=0 |
| ✅ | Cloud NeoForge: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Forge: installed | 47.4.28, launch argsfile libraries/net/minecraftforge/forge/1.20.1-47.4.28/unix_args.txt |
| ✅ | Cloud Forge: starts and reaches 'Done' (46s) | state=running |
| ✅ | Cloud Forge: graceful stop (4s) | state=stopped exit=0 |
| ✅ | Cloud Forge: world saved on stop | save messages in log=True, level.dat updated=True |
| ✅ | Daemon: autostarts server | state=running |
| ✅ | Daemon: SIGTERM (reboot) stops servers cleanly | state=stopped exit=0 |
| ✅ | Daemon: world saved during shutdown |  |
| ✅ | TUI: Start button launches the server |  |
| ✅ | TUI: Stop button stops + saves the server |  |

## Real click-through (UI) - 19/19 passed

| | Step | Details |
|---|---|---|
| ✅ | New server button opens the wizard |  |
| ✅ | Create server button starts the install |  |
| ✅ | Install finishes and Done goes back to the panel | Done - go to server |
| ✅ | New server is selected in the panel |  |
| ✅ | No voice section before a voice mod is installed |  |
| ✅ | Mods > Search finds Simple Voice Chat | Simple Voice Chat |
| ✅ | Mods > Install mod downloads it (+ dependencies) | ['Installing Simple Voice Chat for Fabric 1.21.1 (+ required dependencies)...', '  + voicechat-fabric-1.21.1-2.6.22.jar', 'Installed 1 file(s).'] |
| ✅ | Voice chat jar is in the mods folder | ['voicechat-fabric-1.21.1-2.6.22.jar'] |
| ✅ | Voice chat section appears in Settings |  |
| ✅ | Typing a voice port saves it to the mod config | #Minecraft server properties
port=24490 |
| ✅ | Firewall info lists the voice port |  |
| ✅ | Start button starts the server | running |
| ✅ | Voice chat is listening on UDP 24490 | [{'name': 'Simple Voice Chat', 'port': 24490, 'listening': True}] |
| ✅ | Header shows 'Voice chat ... UDP 24490 listening' | ['Voice chat: Simple Voice Chat on UDP 24490 listening   ', 'Online (0): nobody'] |
| ✅ | Stop button stops the server cleanly |  |
| ✅ | Wizard > Modrinth search shows results | 7 |
| ✅ | Wizard > clicking a modpack loads its versions |  |
| ✅ | Wizard > CurseForge search without a key explains what's needed | ['Enter your CurseForge API key first'] |
| ✅ | Escape leaves the wizard |  |
