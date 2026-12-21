#!/bin/bash
# Replay a validated plan, then wait for the user to open the USB MTP responder.
set -eu
cd "$(dirname "$0")/../.."
test "$#" -eq 2 || { echo 'usage: cycle.sh SWITCH_IP PLAN.json' >&2; exit 2; }
result=0
./nx-pilot run "$1" --plan "$2" || result=$?
echo "Plan ended ($result). Waiting up to 10 minutes for DBI MTP." >&2
./nx-pilot pull --wait 600
exit "$result"
