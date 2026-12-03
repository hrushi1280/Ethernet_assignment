#!/usr/bin/env python3
"""Simple TCP client. Usage: tcp_client.py [server_ip] [port]"""
import socket, sys

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as c:
    c.connect((HOST, PORT))                        # SYN -> SYN/ACK -> ACK
    print(f"[TCP client] connected from port {c.getsockname()[1]} to {HOST}:{PORT}")
    c.sendall(b"Hello server, this is client over TCP\n")
    print(f"[TCP client] reply: {c.recv(1024).decode(errors='replace').strip()}")
print("[TCP client] closed")
