import sys, time
print("[12:00:00] [main/INFO]: Loading 312 mods", flush=True)
time.sleep(0.5)
print("[12:00:01] [Server thread/INFO]: Done (1.234s)! For help, type \"help\"", flush=True)
for line in sys.stdin:
    c = line.strip()
    if c == "stop":
        print("[12:00:09] [Server thread/INFO]: Stopping server", flush=True); time.sleep(0.3); sys.exit(0)
    elif c == "crash":
        print("[Server thread/ERROR]: boom", flush=True); sys.exit(1)
    elif c.startswith("join "):
        print(f"[12:00:05] [Server thread/INFO]: {c[5:]} joined the game", flush=True)
    else:
        print(f"[12:00:05] [Server thread/INFO]: Unknown or echo: {c}", flush=True)
