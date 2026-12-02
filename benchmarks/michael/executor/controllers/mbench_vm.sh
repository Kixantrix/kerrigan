#!/bin/bash
# Bench grading VM (Colima profile "mbench", 6 CPU / 16 GiB / 100 GiB). Never touches the default profile or
# pa-dev-postgres. Stop it during any Mac Inkling window and when grading is idle for a long time.
# usage: mbench_vm.sh start|stop|status   (start keeps the user's current docker context unchanged)
set -u
case "$1" in
  start) CTX=$(docker context show 2>/dev/null); colima start -p mbench --cpu 6 --memory 16 --disk 100 --arch aarch64
         [ -n "$CTX" ] && docker context use "$CTX" >/dev/null ;;
  stop)  colima stop -p mbench ;;
  status) colima list | awk 'NR==1 || $1=="mbench"' ;;
  *) echo "usage: $0 start|stop|status"; exit 2 ;;
esac
