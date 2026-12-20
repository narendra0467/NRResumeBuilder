#!/bin/sh
# Starts NR Resume Builder (if it is not running), waits until it answers, then opens it.
# macOS: double-click (or use the "Resume Builder" app setup.py made). Linux: sh start.command
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python3
up() { "$PY" -c "import socket,sys;s=socket.socket();s.settimeout(0.5);sys.exit(0 if s.connect_ex(('127.0.0.1',5100))==0 else 1)"; }
if ! up; then
  nohup "$PY" server.py >/dev/null 2>&1 &
  i=0
  while [ $i -lt 40 ] && ! up; do sleep 0.5; i=$((i+1)); done
fi
if command -v open >/dev/null 2>&1; then
  open "http://127.0.0.1:5100/"
else
  xdg-open "http://127.0.0.1:5100/" >/dev/null 2>&1 &
fi
