#!/usr/bin/env python3
"""
Render Wireshark-style PNG views (packet list + details + hex) from the .pcapng files.
These are SAMPLE renderings. For submission, replace screenshots/*.png with real
screenshots from the Wireshark GUI taken on your own captures.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scapy.all import rdpcap, Ether, ARP, IP, ICMP, TCP, UDP, Raw

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CAP, OUT = os.path.join(BASE, "wireshark"), os.path.join(BASE, "screenshots")
COLORS = {"ARP": "#faf0d7", "ICMP": "#fce0ff", "TCP": "#e7e6ff", "UDP": "#daeeff"}

def tcp_flags(f):
    names = [(0x02, "SYN"), (0x10, "ACK"), (0x08, "PSH"), (0x01, "FIN"), (0x04, "RST")]
    return ", ".join(n for b, n in names if int(f) & b)

def row(i, p, t0):
    t = float(p.time) - t0
    if p.haslayer(ARP):
        a = p[ARP]
        src, dst = p[Ether].src, p[Ether].dst
        if a.op == 1: info = f"Who has {a.pdst}? Tell {a.psrc}"
        else:         info = f"{a.psrc} is at {a.hwsrc}"
        return (i, t, src, "Broadcast" if dst == "ff:ff:ff:ff:ff:ff" else dst, "ARP", len(p), info)
    ip = p[IP]
    if p.haslayer(ICMP):
        ic = p[ICMP]; kind = "request" if ic.type == 8 else "reply"
        info = f"Echo (ping) {kind}  id=0x{ic.id:04x}, seq={ic.seq}, ttl={ip.ttl}"
        return (i, t, ip.src, ip.dst, "ICMP", len(p), info)
    if p.haslayer(TCP):
        tc = p[TCP]; pl = len(tc.payload)
        info = f"{tc.sport} \u2192 {tc.dport} [{tcp_flags(tc.flags)}] Seq={tc.seq} Ack={tc.ack} Len={pl}"
        return (i, t, ip.src, ip.dst, "TCP", len(p), info)
    u = p[UDP]
    return (i, t, ip.src, ip.dst, "UDP", len(p), f"{u.sport} \u2192 {u.dport} Len={len(u.payload)}")

def details(p):
    L = [f"Frame: {len(p)} bytes on wire ({len(p)*8} bits)"]
    e = p[Ether]
    L += [f"\u25b8 Ethernet II, Src: {e.src}, Dst: {e.dst}", f"      Destination: {e.dst}",
          f"      Source: {e.src}", f"      Type: {'ARP (0x0806)' if p.haslayer(ARP) else 'IPv4 (0x0800)'}"]
    if p.haslayer(ARP):
        a = p[ARP]
        L += ["\u25b8 Address Resolution Protocol (" + ("request" if a.op == 1 else "reply") + ")",
              "      Hardware type: Ethernet (1)   Protocol type: IPv4 (0x0800)",
              "      Hardware size: 6   Protocol size: 4",
              f"      Opcode: {'request (1)' if a.op == 1 else 'reply (2)'}",
              f"      Sender MAC: {a.hwsrc}   Sender IP: {a.psrc}",
              f"      Target MAC: {a.hwdst}   Target IP: {a.pdst}"]
        return L
    ip = p[IP]
    L += [f"\u25b8 Internet Protocol Version 4, Src: {ip.src}, Dst: {ip.dst}",
          f"      Version: 4   Header Length: 20 bytes   TTL: {ip.ttl}   Total Length: {ip.len}",
          f"      Protocol: {'ICMP (1)' if p.haslayer(ICMP) else 'TCP (6)' if p.haslayer(TCP) else 'UDP (17)'}"]
    if p.haslayer(ICMP):
        ic = p[ICMP]
        L += ["\u25b8 Internet Control Message Protocol",
              f"      Type: {ic.type} ({'Echo (ping) request' if ic.type == 8 else 'Echo (ping) reply'})   Code: 0",
              f"      Identifier: 0x{ic.id:04x}   Sequence number: {ic.seq}   Data: {len(ic.payload)} bytes"]
    elif p.haslayer(TCP):
        t = p[TCP]
        L += ["\u25b8 Transmission Control Protocol",
              f"      Source Port: {t.sport}   Destination Port: {t.dport}",
              f"      Sequence Number: {t.seq}   Acknowledgment Number: {t.ack}",
              f"      Flags: {tcp_flags(t.flags)}   Window: {t.window}   Payload: {len(t.payload)} bytes"]
    else:
        u = p[UDP]
        L += ["\u25b8 User Datagram Protocol",
              f"      Source Port: {u.sport}   Destination Port: {u.dport}   Length: {u.len}",
              f"\u25b8 Data ({len(u.payload)} bytes): {bytes(u.payload).decode(errors='replace')}"]
    return L

def hexdump(p, n=64):
    b = bytes(p)[:n]; out = []
    for i in range(0, len(b), 16):
        ch = b[i:i+16]
        out.append(f"{i:04x}  {' '.join(f'{x:02x}' for x in ch):<47}  {''.join(chr(x) if 32 <= x < 127 else '.' for x in ch)}")
    return out

def render(name, title, sel, filt):
    pk = rdpcap(os.path.join(CAP, f"{name}_capture.pcapng"))
    t0 = float(pk[0].time)
    rows = [row(i + 1, p, t0) for i, p in enumerate(pk)]
    H = 4.0 + 0.27 * len(rows) + 0.2 * 22
    fig = plt.figure(figsize=(14, H), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 140); ax.set_ylim(0, H * 10); ax.axis("off")
    y = H * 10
    ax.add_patch(Rectangle((0, y - 6), 140, 6, color="#2b2b2b"))
    ax.text(2, y - 4, f"{title}    \u2014    Wireshark-style view (sample rendering of wireshark/{name}_capture.pcapng)",
            color="white", fontsize=9, family="DejaVu Sans")
    y -= 6
    ax.add_patch(Rectangle((0, y - 5), 140, 5, color="#e8f4e8"))
    ax.text(2, y - 3.5, f"Display filter:  {filt}", fontsize=9, family="DejaVu Sans Mono")
    y -= 5
    cols = [(2, "No."), (9, "Time"), (19, "Source"), (46, "Destination"), (73, "Proto"), (83, "Len"), (92, "Info")]
    ax.add_patch(Rectangle((0, y - 4), 140, 4, color="#d8d8d8"))
    for x, h in cols: ax.text(x, y - 2.9, h, fontsize=8.5, weight="bold", family="DejaVu Sans")
    y -= 4
    for r in rows:
        c = COLORS[r[4]]
        if r[0] == sel: c = "#3b78d8"
        ax.add_patch(Rectangle((0, y - 2.7), 140, 2.7, color=c))
        tc = "white" if r[0] == sel else "black"
        vals = [str(r[0]), f"{r[1]:.6f}", r[2], r[3], r[4], str(r[5]), r[6]]
        for (x, _), v in zip(cols, vals):
            ax.text(x, y - 2.0, v, fontsize=7.8, family="DejaVu Sans Mono", color=tc)
        y -= 2.7
    y -= 2
    ax.add_patch(Rectangle((0, y - 4), 140, 4, color="#d8d8d8"))
    ax.text(2, y - 2.9, f"Packet details (packet {sel} selected)", fontsize=8.5, weight="bold"); y -= 4
    for ln in details(pk[sel - 1]):
        ax.text(2, y - 2.2, ln, fontsize=7.8, family="DejaVu Sans Mono"); y -= 2.4
    y -= 1.5
    ax.add_patch(Rectangle((0, y - 4), 140, 4, color="#d8d8d8"))
    ax.text(2, y - 2.9, "Packet bytes", fontsize=8.5, weight="bold"); y -= 4
    for ln in hexdump(pk[sel - 1]):
        ax.text(2, y - 2.2, ln, fontsize=7.8, family="DejaVu Sans Mono"); y -= 2.4
    fig.savefig(os.path.join(OUT, f"{name}_analysis.png")); plt.close(fig)
    print("wrote", f"{name}_analysis.png")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    render("arp",  "ARP Analysis",  1, "arp")
    render("icmp", "ICMP Analysis", 1, "icmp")
    render("tcp",  "TCP Analysis",  1, "tcp.port == 5000")
    render("udp",  "UDP Analysis",  1, "udp.port == 6000")

def autocrop():
    """Trim the blank space below the last drawn row."""
    from PIL import Image, ImageChops
    for n in ("arp", "icmp", "tcp", "udp"):
        p = os.path.join(OUT, f"{n}_analysis.png")
        im = Image.open(p).convert("RGB")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bbox = ImageChops.difference(im, bg).getbbox()
        if bbox:
            im.crop((0, 0, im.size[0], min(im.size[1], bbox[3] + 14))).save(p)
if __name__ == "__main__":
    autocrop()
