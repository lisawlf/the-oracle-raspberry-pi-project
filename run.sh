#!/bin/bash
# Starts The Oracle and restarts it if it crashes.
cd "$(dirname "$0")"
while true; do
  /usr/bin/python3 oracle.py "$@" && exit 0
  sleep 3
done
