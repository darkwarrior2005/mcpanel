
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
