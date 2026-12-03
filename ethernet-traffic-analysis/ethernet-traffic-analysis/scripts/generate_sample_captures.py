#!/usr/bin/env python3
"""
Generate SAMPLE .pcapng captures (ARP, ICMP, TCP, UDP) with Scapy.

These are reference captures with correct protocol structure so the repo is
complete and the analysis can be reproduced offline. For your submission,
replace them with REAL captures taken on your own machine using
scripts/capture_all.sh (see README).

Usage:  python3 scripts/generate_sample_captures.py
"""
import os
from scapy.all import Ether, ARP, IP, ICMP, TCP, UDP, Raw, PcapNgWriter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "wireshark")
os.makedirs(OUT, exist_ok=True)

CLIENT_MAC, CLIENT_IP = "08:00:27:aa:bb:01", "192.168.1.10"
SERVER_MAC, SERVER_IP = "08:00:27:cc:dd:02", "192.168.1.20"
GW_MAC, GW_IP = "52:54:00:12:35:01", "192.168.1.1"
BCAST = "ff:ff:ff:ff:ff:ff"

t = [1700000000.0]
def stamp(p, dt=0.0008):
    t[0] += dt
    p.time = t[0]
    return p

def write(name, pkts):
    path = os.path.join(OUT, name)
    w = PcapNgWriter(path)
    for p in pkts:
        w.write(p)
    w.close()
    print(f"wrote {path} ({len(pkts)} packets)")

def arp():
    pk = [
        stamp(Ether(src=CLIENT_MAC, dst=BCAST) / ARP(op=1, hwsrc=CLIENT_MAC, psrc=CLIENT_IP,
              hwdst="00:00:00:00:00:00", pdst=SERVER_IP)),
        stamp(Ether(src=SERVER_MAC, dst=CLIENT_MAC) / ARP(op=2, hwsrc=SERVER_MAC, psrc=SERVER_IP,
              hwdst=CLIENT_MAC, pdst=CLIENT_IP)),
        stamp(Ether(src=CLIENT_MAC, dst=BCAST) / ARP(op=1, hwsrc=CLIENT_MAC, psrc=CLIENT_IP,
              hwdst="00:00:00:00:00:00", pdst=GW_IP), 2.0),
        stamp(Ether(src=GW_MAC, dst=CLIENT_MAC) / ARP(op=2, hwsrc=GW_MAC, psrc=GW_IP,
              hwdst=CLIENT_MAC, pdst=CLIENT_IP)),
    ]
    write("arp_capture.pcapng", pk)

def icmp():
    pk, ident = [], 0x1a2b
    payload = bytes(range(0x10, 0x10 + 56))
    for seq in range(1, 5):
        req = Ether(src=CLIENT_MAC, dst=SERVER_MAC) / IP(src=CLIENT_IP, dst=SERVER_IP, ttl=64, id=0x1000+seq) / \
              ICMP(type=8, id=ident, seq=seq) / Raw(payload)
        rep = Ether(src=SERVER_MAC, dst=CLIENT_MAC) / IP(src=SERVER_IP, dst=CLIENT_IP, ttl=64, id=0x2000+seq) / \
              ICMP(type=0, id=ident, seq=seq) / Raw(payload)
        pk.append(stamp(req, 1.0 if seq > 1 else 0.001))
        pk.append(stamp(rep, 0.0004))
    write("icmp_capture.pcapng", pk)

def tcp():
    pk = []
    cp, sp = 49152, 5000
    cs, ss = 1000, 5000
    ec, es = Ether(src=CLIENT_MAC, dst=SERVER_MAC), Ether(src=SERVER_MAC, dst=CLIENT_MAC)
    ipc = lambda: IP(src=CLIENT_IP, dst=SERVER_IP, flags="DF")
    ips = lambda: IP(src=SERVER_IP, dst=CLIENT_IP, flags="DF")
    opts = [("MSS", 1460), ("SAckOK", b""), ("WScale", 7)]
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="S", seq=cs, window=64240, options=opts)))
    pk.append(stamp(es / ips() / TCP(sport=sp, dport=cp, flags="SA", seq=ss, ack=cs+1, window=65160, options=opts)))
    cs += 1; ss += 1
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="A", seq=cs, ack=ss, window=502)))
    msg = b"Hello server, this is client over TCP\n"
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="PA", seq=cs, ack=ss) / Raw(msg), 0.01))
    cs += len(msg)
    pk.append(stamp(es / ips() / TCP(sport=sp, dport=cp, flags="A", seq=ss, ack=cs)))
    rsp = b"ACK from server: message received\n"
    pk.append(stamp(es / ips() / TCP(sport=sp, dport=cp, flags="PA", seq=ss, ack=cs) / Raw(rsp), 0.002))
    ss += len(rsp)
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="A", seq=cs, ack=ss)))
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="FA", seq=cs, ack=ss), 0.05))
    pk.append(stamp(es / ips() / TCP(sport=sp, dport=cp, flags="A", seq=ss, ack=cs+1)))
    pk.append(stamp(es / ips() / TCP(sport=sp, dport=cp, flags="FA", seq=ss, ack=cs+1)))
    pk.append(stamp(ec / ipc() / TCP(sport=cp, dport=sp, flags="A", seq=cs+1, ack=ss+1)))
    write("tcp_capture.pcapng", pk)

def udp():
    pk, cp, sp = [], 50000, 6000
    for i in range(1, 4):
        q, a = f"PING-{i} from UDP client".encode(), f"PONG-{i} from UDP server".encode()
        pk.append(stamp(Ether(src=CLIENT_MAC, dst=SERVER_MAC) / IP(src=CLIENT_IP, dst=SERVER_IP) /
                        UDP(sport=cp, dport=sp) / Raw(q), 0.5 if i > 1 else 0.001))
        pk.append(stamp(Ether(src=SERVER_MAC, dst=CLIENT_MAC) / IP(src=SERVER_IP, dst=CLIENT_IP) /
                        UDP(sport=sp, dport=cp) / Raw(a), 0.0005))
    write("udp_capture.pcapng", pk)

if __name__ == "__main__":
    arp(); icmp(); tcp(); udp()
