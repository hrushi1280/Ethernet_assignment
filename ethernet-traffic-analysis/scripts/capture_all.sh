#!/usr/bin/env bash
# Captures REAL traffic for the four activities using tcpdump (.pcapng via -w).
# Run with sudo. Usage: sudo bash scripts/capture_all.sh <interface> <peer_ip> [gateway_ip]
#   <interface>  e.g. eth0 / enp0s3 / wlan0 (see `ip -br addr`)
#   <peer_ip>    another host (VM / second laptop / Raspberry Pi). For a single-machine
#                test use "lo" as interface and 127.0.0.1 as peer (no ARP on loopback).
# Open the resulting files in Wireshark and take the four screenshots.
set -euo pipefail
IFACE="${1:?interface required}"; PEER="${2:?peer ip required}"; GW="${3:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$HERE/../wireshark"; mkdir -p "$OUT"

cap() {  # cap <name> <bpf filter> <command to generate traffic>
  local name="$1" filter="$2"; shift 2
  tcpdump -i "$IFACE" -w "$OUT/${name}_capture.pcapng" -F pcapng "$filter" >/dev/null 2>&1 &
  local pid=$!; sleep 1
  "$@" || true
  sleep 1; kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
  echo "saved $OUT/${name}_capture.pcapng"
}

echo "== ARP =="
ip neigh flush "$PEER" 2>/dev/null || true         # force a fresh ARP resolution
cap arp "arp" ping -c 2 "$PEER"

echo "== ICMP =="
cap icmp "icmp and host $PEER" ping -c 4 "$PEER"

echo "== TCP (server on $PEER:5000 must be running: python3 scripts/tcp_server.py) =="
cap tcp "tcp port 5000 and host $PEER" python3 "$HERE/tcp_client.py" "$PEER" 5000

echo "== UDP (server on $PEER:6000 must be running: python3 scripts/udp_server.py) =="
cap udp "udp port 6000 and host $PEER" python3 "$HERE/udp_client.py" "$PEER" 6000 3

echo "Done. Open the .pcapng files in Wireshark and save screenshots to screenshots/."
