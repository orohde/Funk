#!/bin/sh
# Started as root (e.g. from an Unraid template): make /data writable for PUID:PGID,
# then drop privileges. Started with --user: nothing to do.
set -e
if [ "$(id -u)" = "0" ]; then
  PUID="${PUID:-99}"; PGID="${PGID:-100}"
  umask "${UMASK:-0002}"
  mkdir -p "${FUNK_DATA:-/data}"
  chown -R "$PUID:$PGID" "${FUNK_DATA:-/data}"
  exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups -- "$@"
fi
[ -n "$UMASK" ] && umask "$UMASK"
exec "$@"
