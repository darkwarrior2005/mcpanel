#!/usr/bin/env bash
# Update MCPanel in place.
#
#   ./update.sh                    update, verify, then ask about restarting running servers
#   ./update.sh --restart-servers  also restart running servers (no question)
#   ./update.sh --no-restart       never restart running servers
#
# * pulls the newest tested code (if this folder is a git clone)
# * replaces only MCPanel's program files inside the existing install
# * checks the new version works (`mcpanel check`) - rolls back automatically if not
# * brings existing servers up to date (e.g. gives voice chat mods their own ports)
# * restarts the background service WITHOUT stopping your running servers
#
# Your servers, worlds, mods, backups and settings in ~/mcpanel are never deleted.
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${MCPANEL_PREFIX:-$HOME/.local/share/mcpanel}"
VENV="$PREFIX/venv"
DATA_DIR="${MCPANEL_HOME:-$HOME/mcpanel}"
export MCPANEL_HOME="$DATA_DIR"
RESTART=ask
for a in "$@"; do
  case "$a" in
    --restart-servers) RESTART=yes ;;
    --no-restart) RESTART=no ;;
    -h|--help) sed -n 2,15p "$0"; exit 0 ;;
  esac
done

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*"; }
py()   { (cd / && "$VENV/bin/python" "$@"); }       # never import from this source folder

if [ ! -x "$VENV/bin/python" ]; then
  warn "MCPanel is not installed yet (no $VENV). Run ./install.sh first."
  exit 1
fi
OLD_VER="${MCPANEL_OLD_VER:-$(py -c 'import mcpanel; print(mcpanel.__version__)' 2>/dev/null || echo "?")}"
IS_GIT=no; OLD_COMMIT=""
if [ -d "$SRC_DIR/.git" ]; then
  IS_GIT=yes
  OLD_COMMIT="${MCPANEL_OLD_COMMIT:-$(git -C "$SRC_DIR" rev-parse HEAD)}"
fi

install_code() {
  "$VENV/bin/pip" install --quiet --no-deps --force-reinstall "$SRC_DIR"
  "$VENV/bin/pip" install --quiet "$SRC_DIR"      # adds any newly required dependency
  rm -rf "$SRC_DIR/build" "$SRC_DIR"/*.egg-info
}

# 1. newest code
if [ "$IS_GIT" = yes ] && [ -z "${MCPANEL_PULLED:-}" ]; then
  say "Downloading the latest version from GitHub"
  BEFORE=$(sha1sum "$SRC_DIR/update.sh" | cut -d' ' -f1)
  if ! git -C "$SRC_DIR" pull --ff-only; then
    warn "git pull failed (did you edit files in $SRC_DIR?)."
    warn "Fix with:  git -C \"$SRC_DIR\" stash && ./update.sh"
    exit 1
  fi
  if [ "$(sha1sum "$SRC_DIR/update.sh" | cut -d' ' -f1)" != "$BEFORE" ]; then
    say "The update script itself was updated - continuing with the new one"
    export MCPANEL_PULLED=1 MCPANEL_OLD_VER="$OLD_VER" MCPANEL_OLD_COMMIT="$OLD_COMMIT"
    exec bash "$SRC_DIR/update.sh" "$@"
  fi
elif [ "$IS_GIT" = yes ]; then
  :
else
  say "Not a git clone - updating from the files in $SRC_DIR"
fi

# 2. install + verify (roll back if the new version doesn't work)
say "Updating MCPanel's program files"
install_code
say "Checking the new version and your servers"
if ! py -m mcpanel check; then
  warn "The new version failed its check."
  if [ "$IS_GIT" = yes ] && [ "$(git -C "$SRC_DIR" rev-parse HEAD)" != "$OLD_COMMIT" ]; then
    warn "Rolling back to the version you had before ($OLD_VER)..."
    git -C "$SRC_DIR" reset -q --hard "$OLD_COMMIT"
    install_code
    if py -m mcpanel --version >/dev/null 2>&1; then
      say "Rolled back - MCPanel $OLD_VER works as before."
    else
      warn "Rollback failed too - run ./install.sh to reinstall."
    fi
  fi
  warn "Nothing else was changed. Please report the messages above."
  exit 1
fi
NEW_VER=$(py -c 'import mcpanel; print(mcpanel.__version__)')

# 3. background service: restart it without stopping servers
if command -v systemctl >/dev/null && systemctl is-active --quiet mcpanel 2>/dev/null; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  if [ "$OLD_VER" = "1.0.0" ] || [ "$OLD_VER" = "?" ]; then
    warn "One-time note: your old version can't restart its service without stopping servers."
    warn "Running servers will be SAVED and stopped now; autostart ones come right back."
  fi
  mkdir -p "$DATA_DIR/run"
  touch "$DATA_DIR/run/keep-servers"
  say "Restarting the background service (your servers keep running)"
  $SUDO systemctl restart mcpanel
  sleep 2
  if systemctl is-active --quiet mcpanel; then
    say "Service is running the new version"
  else
    warn "Service did not come back - check: journalctl -u mcpanel -n 50"
  fi
  rm -f "$DATA_DIR/run/keep-servers"
fi

# 4. running servers keep the old code until they restart - offer to do it now
RUNNING=$(py -c '
from mcpanel import control, instances
print(" ".join(i.id for i in instances.list_instances() if control.is_running(i)))')
if [ -n "$RUNNING" ]; then
  if [ "$RESTART" = ask ]; then
    if [ -t 0 ]; then
      echo
      echo "Running servers: $RUNNING"
      read -rp "Restart them now so they use the new version (players get disconnected briefly)? [y/N] " ans
      case "${ans:-n}" in [yY]*) RESTART=yes ;; *) RESTART=no ;; esac
    else
      RESTART=no
    fi
  fi
  if [ "$RESTART" = yes ]; then
    for id in $RUNNING; do
      say "Restarting $id (world is saved first)"
      py -m mcpanel cmd "$id" "say [MCPanel] Server restarting for an update - back in a minute" || true
      sleep 3
      py -m mcpanel stop "$id"
      py -m mcpanel start "$id"
    done
    py -m mcpanel check --no-fix | grep -E "running" || true
  else
    echo "    Servers still running the old version: $RUNNING"
    echo "    Restart them (R in the panel) when convenient."
  fi
fi

echo
say "Updated MCPanel $OLD_VER -> $NEW_VER"
echo "    Close and reopen 'mcpanel' if it is open."
