#!/usr/bin/env python3
"""Simple UDP client. Usage: udp_client.py [server_ip] [port] [count]"""
import socket, sys, time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 3

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(3)
    for i in range(1, COUNT + 1):
        s.sendto(f"PING-{i} from UDP client".encode(), (HOST, PORT))
        try:
            data, _ = s.recvfrom(1024)
            print(f"[UDP client] reply: {data.decode(errors='replace')}")
        except socket.timeout:
            print(f"[UDP client] no reply for PING-{i} (UDP gives no delivery guarantee)")
        time.sleep(0.5)
