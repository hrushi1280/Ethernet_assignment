#!/usr/bin/env bash
# Runs every required Linux networking command and saves the output to logs/.
# Usage: bash scripts/linux_commands.sh [target_ip_for_ping]
TARGET="${1:-8.8.8.8}"
LOG="$(dirname "$0")/../logs/linux_commands_output.txt"
mkdir -p "$(dirname "$LOG")"

run() {
  echo "================================================================" | tee -a "$LOG"
  echo "\$ $*"                                                            | tee -a "$LOG"
  echo "----------------------------------------------------------------" | tee -a "$LOG"
  "$@" 2>&1 | tee -a "$LOG"
  echo | tee -a "$LOG"
}

: > "$LOG"
echo "Captured on: $(date)  host: $(hostname)" | tee -a "$LOG"
run ip addr
run ip -br addr
run ip route
run arp -a
run ip neigh                    # modern replacement for arp -a
run ping -c 4 "$TARGET"
run ss -tuln                    # listening TCP/UDP sockets (numeric)
run ss -tunap                   # all sockets with owning process (use sudo to see all)
run netstat -tuln
run netstat -rn                 # kernel routing table
run hostname -I
echo "Saved to $LOG"
