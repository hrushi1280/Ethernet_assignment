#!/usr/bin/env python3
"""Simple UDP server: replies PONG-n to each datagram (no connection). Usage: udp_server.py [host] [port] [count]"""
import socket, sys

HOST = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 3

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.bind((HOST, PORT))
    print(f"[UDP server] listening on {HOST}:{PORT}")
    for i in range(1, COUNT + 1):
        data, addr = s.recvfrom(1024)              # no accept(), no handshake
        print(f"[UDP server] {addr[0]}:{addr[1]} -> {data.decode(errors='replace')}")
        s.sendto(f"PONG-{i} from UDP server".encode(), addr)
