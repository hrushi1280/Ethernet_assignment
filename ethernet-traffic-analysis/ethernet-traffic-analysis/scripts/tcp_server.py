#!/usr/bin/env python3
"""Simple TCP server: accepts one connection, echoes an acknowledgement. Usage: tcp_server.py [host] [port]"""
import socket, sys

HOST = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(1)
    print(f"[TCP server] listening on {HOST}:{PORT}")
    conn, addr = srv.accept()                      # completes the 3-way handshake
    with conn:
        print(f"[TCP server] connection from {addr[0]}:{addr[1]}")
        data = conn.recv(1024)
        print(f"[TCP server] received: {data.decode(errors='replace').strip()}")
        conn.sendall(b"ACK from server: message received\n")
    print("[TCP server] connection closed")
