#!/bin/sh
# Stops NR Resume Builder (whatever is listening on port 5100).
pids=$(lsof -ti tcp:5100 -sTCP:LISTEN 2>/dev/null)
if [ -n "$pids" ]; then
  kill $pids && echo "NR Resume Builder stopped."
else
  echo "NR Resume Builder was not running."
fi
