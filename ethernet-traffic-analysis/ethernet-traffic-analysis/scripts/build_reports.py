#!/usr/bin/env python3
"""Builds docs/Study_Report.pdf and docs/Analysis_Report.pdf with ReportLab."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, Preformatted, Image, KeepTogether)

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS, SHOTS = os.path.join(BASE, "docs"), os.path.join(BASE, "screenshots")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=16, spaceBefore=14, spaceAfter=6, textColor=colors.HexColor("#1f3a5f"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
B  = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10, leading=14.5, spaceAfter=5)
SM = ParagraphStyle("SM", parent=B, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
CELL = ParagraphStyle("CELL", parent=B, fontSize=8.8, leading=11.5, spaceAfter=0)
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=7.8, leading=9.6, backColor=colors.HexColor("#f4f4f4"),
                      borderPadding=5, spaceAfter=8)
TITLE = ParagraphStyle("T", parent=ss["Title"], fontSize=22, textColor=colors.HexColor("#1f3a5f"))

def P(t, s=B): return Paragraph(t, s)
def bullets(items): return [P("&bull; " + i) for i in items]
def code(t): return Preformatted(t.strip("\n"), CODE)

def table(rows, widths, header=True, hdr_color="#1f3a5f"):
    data = [[Paragraph(str(c), CELL) for c in r] for r in rows]
    if header:
        data[0] = [Paragraph(f"<font color='white'><b>{c}</b></font>", CELL) for c in rows[0]]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#f2f6fb")])]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(hdr_color)))
    t.setStyle(TableStyle(st)); return t

def field_diagram(cells, total_w=17*cm, colors_=None):
    """Horizontal protocol-header diagram: cells = [(label, relative width)]"""
    tot = sum(w for _, w in cells)
    widths = [total_w * w / tot for _, w in cells]
    pal = colors_ or ["#cfe2f3", "#d9ead3", "#fff2cc", "#f4cccc", "#d9d2e9", "#fce5cd", "#d0e0e3"]
    t = Table([[Paragraph(f"<b>{l}</b>", ParagraphStyle("x", parent=CELL, alignment=1, fontSize=8)) for l, _ in cells]],
              colWidths=widths, rowHeights=[1.2*cm])
    st = [("GRID", (0, 0), (-1, -1), 0.6, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    for i in range(len(cells)): st.append(("BACKGROUND", (i, 0), (i, 0), colors.HexColor(pal[i % len(pal)])))
    t.setStyle(TableStyle(st)); return t

def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.grey)
    canvas.drawString(2*cm, 1.1*cm, "Ethernet Communication Investigation and Traffic Analysis using Linux")
    canvas.drawRightString(A4[0] - 2*cm, 1.1*cm, f"Page {doc.page}"); canvas.restoreState()

def build(name, story, title):
    SimpleDocTemplate(os.path.join(DOCS, name), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                      topMargin=1.8*cm, bottomMargin=1.8*cm, title=title,
                      author="Student").build(story, onFirstPage=footer, onLaterPages=footer)
    print("wrote", name)

def cover(title, sub):
    return [Spacer(1, 3*cm), P(title, TITLE), Spacer(1, 6), P(sub, ParagraphStyle("s", parent=B, fontSize=12, alignment=1)),
            Spacer(1, 10),
            table([["Course", "Automotive Communication Networks"],
                   ["Project", "Ethernet Communication Investigation and Traffic Analysis using Linux"],
                   ["Type", "Individual project"],
                   ["Name / Roll No.", "&lt;your name&gt; / &lt;your roll no.&gt;"],
                   ["Lab topology used", "Client 192.168.1.10 (MAC 08:00:27:aa:bb:01) &harr; Server 192.168.1.20 (MAC 08:00:27:cc:dd:02), gateway 192.168.1.1"]],
                  [4*cm, 13*cm], header=False),
            Spacer(1, 6),
            P("<b>Note:</b> packet values quoted in this report come from the capture files in <font face='Courier'>wireshark/</font>. "
              "If you re-capture on your own network, your MAC/IP addresses, ports and timestamps will differ; the structure and "
              "behaviour described here stay the same.", SM),
            PageBreak()]

# =====================================================================
# STUDY REPORT
# =====================================================================
def study():
    s = cover("Study Report", "Ethernet, TCP/IP and Linux networking fundamentals")
    s += [P("1. Introduction", H1),
          P("Ethernet is the dominant wired LAN technology and is now widely used inside vehicles (100BASE-T1 / 1000BASE-T1) for "
            "high-bandwidth links between cameras, radar, ADAS controllers, infotainment, data loggers and central compute. "
            "Application protocols such as SOME/IP, DoIP and AVB/TSN all sit on top of the same stack studied here: "
            "Ethernet (link layer), IPv4 (network layer) and TCP/UDP (transport layer). This report documents the fundamentals "
            "required before building Ethernet-based automotive applications.")]

    s += [P("2. TCP/IP model and encapsulation", H1),
          table([["Layer", "Protocols studied", "PDU name", "Address used"],
                 ["Application", "Client-server programs (this project), HTTP, SOME/IP, DoIP", "Data / message", "Port (via transport)"],
                 ["Transport", "TCP, UDP", "Segment / Datagram", "Port number (16-bit)"],
                 ["Internet (Network)", "IPv4, ICMP, ARP (bridges L2/L3)", "Packet", "IPv4 address (32-bit)"],
                 ["Link (Network Access)", "Ethernet II", "Frame", "MAC address (48-bit)"]],
                [3.2*cm, 6.6*cm, 3.4*cm, 3.8*cm]), Spacer(1, 6),
          P("When an application sends data, each layer adds its own header (encapsulation); the receiver removes them in reverse "
            "order (de-encapsulation). This is analysed with real packets in the Analysis Report.")]

    s += [P("3. Investigation activities", H1)]

    # 3.1 Ethernet frame
    s += [P("3.1 Ethernet frame structure (Ethernet II)", H2),
          field_diagram([("Preamble 7 B", 7), ("SFD 1 B", 3), ("Dest MAC 6 B", 6), ("Src MAC 6 B", 6), ("EtherType 2 B", 4),
                         ("Payload 46&ndash;1500 B", 14), ("FCS 4 B", 4)]),
          Spacer(1, 4),
          table([["Field", "Size", "Purpose"],
                 ["Preamble + SFD", "7 + 1 B", "Bit synchronisation and start-of-frame delimiter. Handled by the NIC hardware; <b>not visible</b> in Wireshark."],
                 ["Destination MAC", "6 B", "Hardware address of the receiving interface (unicast, multicast or broadcast ff:ff:ff:ff:ff:ff)."],
                 ["Source MAC", "6 B", "Hardware address of the sending interface."],
                 ["EtherType", "2 B", "Identifies the payload protocol: 0x0800 = IPv4, 0x0806 = ARP, 0x86DD = IPv6, 0x8100 = 802.1Q VLAN tag."],
                 ["Payload", "46&ndash;1500 B", "Upper-layer packet. Shorter payloads are padded to 46 B so the frame is at least 64 B. 1500 B is the standard MTU."],
                 ["FCS", "4 B", "CRC-32 over the frame for error detection. Usually stripped by the NIC before Wireshark sees it."]],
                [3.2*cm, 2.4*cm, 11.4*cm]),
          P("Frame size on the wire is 64&ndash;1518 B (excluding preamble/SFD). Wireshark typically shows 14 B header + payload, "
            "e.g. a ping frame is 14 + 20 (IP) + 8 (ICMP) + 56 (data) = <b>98 bytes</b>.", SM)]

    # 3.2 MAC
    s += [P("3.2 MAC addressing", H2),
          P("A MAC (Media Access Control) address is a 48-bit identifier burned into the NIC, written as six hex octets "
            "(08:00:27:aa:bb:01). The first 24 bits are the <b>OUI</b> (manufacturer, e.g. 08:00:27 = VirtualBox), the last 24 bits "
            "are assigned by the manufacturer. Bit 0 of the first octet marks multicast (1) vs unicast (0); bit 1 marks locally administered (1) "
            "vs globally unique (0). Broadcast is ff:ff:ff:ff:ff:ff. MAC addresses only have meaning on the local link: "
            "a router rewrites source/destination MAC at every hop, while the IP addresses stay the same.")]

    # 3.3 IPv4
    s += [P("3.3 IPv4 addressing", H2),
          field_diagram([("Ver/IHL", 3), ("DSCP/ECN", 3), ("Total Length", 4), ("Identification", 4), ("Flags/Frag", 4),
                         ("TTL", 2), ("Protocol", 2), ("Header Checksum", 4), ("Source IP 32 b", 5), ("Dest IP 32 b", 5)],
                        colors_=["#cfe2f3", "#d9ead3", "#fff2cc", "#f4cccc", "#d9d2e9"]),
          Spacer(1, 4),
          P("An IPv4 address is 32 bits written in dotted decimal (192.168.1.10). A subnet mask / prefix length (/24 = 255.255.255.0) splits it "
            "into network and host parts. Hosts with the same network part are on the same subnet and can reach each other directly; "
            "anything else is sent to the default gateway."),
          table([["Range", "Type", "Notes"],
                 ["10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16", "Private (RFC 1918)", "Not routed on the internet; used in this lab."],
                 ["127.0.0.0/8", "Loopback", "Traffic never leaves the host (interface <font face='Courier'>lo</font>)."],
                 ["169.254.0.0/16", "Link-local (APIPA)", "Self-assigned when DHCP fails."],
                 ["x.x.x.255 (in /24)", "Directed broadcast", "All hosts in the subnet."]],
                [6.4*cm, 3.8*cm, 6.8*cm])]

    # 3.4 TCP
    s += [P("3.4 TCP protocol", H2),
          P("TCP (RFC 9293) provides a <b>connection-oriented, reliable, ordered byte stream</b>. Key mechanisms: "
            "three-way handshake to open, sequence/acknowledgement numbers for ordering and loss detection, retransmission, "
            "sliding-window flow control, congestion control, and a four-way (FIN) teardown. Header is 20 B minimum."),
          field_diagram([("Source Port 16 b", 4), ("Destination Port 16 b", 4), ("Sequence Number 32 b", 8), ("Acknowledgment Number 32 b", 8),
                         ("Offset/Flags", 3), ("Window", 3), ("Checksum", 3), ("Urgent", 2)]),
          Spacer(1, 4),
          table([["Flag", "Meaning"], ["SYN", "Synchronise sequence numbers (open connection)"], ["ACK", "Acknowledgment field is valid"],
                 ["PSH", "Deliver data to the application immediately"], ["FIN", "Sender has finished sending (graceful close)"],
                 ["RST", "Abort the connection"]], [3*cm, 14*cm])]

    # 3.5 UDP
    s += [P("3.5 UDP protocol", H2),
          P("UDP (RFC 768) is <b>connectionless and unreliable</b>: no handshake, no acknowledgements, no retransmission, no ordering. "
            "Its header is only 8 bytes, so it has minimal overhead and latency, which suits streaming, discovery and "
            "service-oriented automotive messages (e.g. SOME/IP-SD, many SOME/IP events)."),
          field_diagram([("Source Port 16 b", 1), ("Destination Port 16 b", 1), ("Length 16 b", 1), ("Checksum 16 b", 1)])]

    # 3.6 ARP
    s += [P("3.6 ARP protocol", H2),
          P("ARP (RFC 826) resolves a known <b>IPv4 address to a MAC address</b> on the local network. A host broadcasts "
            "<i>&ldquo;Who has 192.168.1.20? Tell 192.168.1.10&rdquo;</i> (opcode 1, EtherType 0x0806, destination ff:ff:ff:ff:ff:ff). "
            "The owner replies by unicast <i>&ldquo;192.168.1.20 is at 08:00:27:cc:dd:02&rdquo;</i> (opcode 2). The result is cached "
            "(<font face='Courier'>ip neigh</font> / <font face='Courier'>arp -a</font>) for some time. ARP packet: hardware type (1), protocol type (0x0800), "
            "hardware size (6), protocol size (4), opcode, sender MAC/IP, target MAC/IP &mdash; 28 bytes.")]

    # 3.7 ICMP
    s += [P("3.7 ICMP protocol", H2),
          P("ICMP (RFC 792) carries control and diagnostic messages inside IPv4 (protocol number 1). Echo Request (type 8) and Echo Reply "
            "(type 0, code 0) implement <font face='Courier'>ping</font>; other messages include Destination Unreachable (3) and Time Exceeded (11, used by traceroute). "
            "An echo message holds an identifier, a sequence number and data that the replier copies back unchanged.")]

    # 3.8 client-server
    s += [P("3.8 Client-server communication", H2),
          P("A <b>server</b> binds to an (IP, port) and waits; a <b>client</b> initiates communication from an ephemeral port (typically 32768&ndash;60999 on Linux, "
            "49152&ndash;65535 IANA range). A connection/flow is identified by the 5-tuple (protocol, src IP, src port, dst IP, dst port). "
            "The project provides Python programs for both transports:"),
          table([["", "TCP", "UDP"],
                 ["Server calls", "socket, bind, listen, accept, recv, send", "socket, bind, recvfrom, sendto"],
                 ["Client calls", "socket, connect, send, recv", "socket, sendto, recvfrom"],
                 ["Files", "scripts/tcp_server.py, tcp_client.py (port 5000)", "scripts/udp_server.py, udp_client.py (port 6000)"]],
                [3*cm, 7*cm, 7*cm])]

    # 3.9 interfaces
    s += [P("3.9 Role of network interfaces", H2),
          P("A network interface is the point where the host attaches to a network: it has a name (eth0, enp0s3, wlan0, lo), a MAC address, "
            "one or more IP addresses, an MTU, and a state (UP/DOWN, LOWER_UP = link detected). The interface hands frames to the driver/NIC for "
            "transmission and delivers received frames to the kernel TCP/IP stack. Wireshark and tcpdump capture on an interface (often in "
            "promiscuous mode) through libpcap. The loopback interface <font face='Courier'>lo</font> (127.0.0.1) is virtual and is used for local testing; "
            "virtual interfaces (bridges, VLANs, veth, docker0) work the same way.")]

    # Linux tools
    s += [PageBreak(), P("4. Linux networking tools", H1),
          P("Outputs below are <b>illustrative samples</b> for the lab topology. Run <font face='Courier'>bash scripts/linux_commands.sh</font> to "
            "store the real output of your machine in <font face='Courier'>logs/linux_commands_output.txt</font>.", SM)]
    tools = [
        ("ip addr", "Shows every interface with link state, MAC (link/ether), IPv4/IPv6 addresses and MTU.",
         """2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000
    link/ether 08:00:27:aa:bb:01 brd ff:ff:ff:ff:ff:ff
    inet 192.168.1.10/24 brd 192.168.1.255 scope global dynamic eth0
       valid_lft 86212sec preferred_lft 86212sec
    inet6 fe80::a00:27ff:feaa:bb01/64 scope link""",
         "<b>UP,LOWER_UP</b> = interface enabled and cable/link present. <b>link/ether</b> = MAC. <b>inet</b> = IPv4 address with /24 prefix and broadcast address."),
        ("ip route", "Prints the kernel routing table: which interface/gateway is used for each destination.",
         """default via 192.168.1.1 dev eth0 proto dhcp metric 100
192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.10 metric 100""",
         "Destinations in 192.168.1.0/24 are delivered directly (ARP for the target). Everything else goes to the <b>default gateway</b> 192.168.1.1 (ARP for the gateway's MAC)."),
        ("arp -a  (or ip neigh)", "Displays the ARP/neighbour cache: IP-to-MAC mappings learned through ARP.",
         """? (192.168.1.1) at 52:54:00:12:35:01 [ether] on eth0
? (192.168.1.20) at 08:00:27:cc:dd:02 [ether] on eth0""",
         "Entries appear after ARP replies; <font face='Courier'>ip neigh</font> additionally shows state (REACHABLE, STALE, FAILED). <font face='Courier'>sudo ip neigh flush all</font> clears the cache to re-trigger ARP."),
        ("ping -c 4 192.168.1.20", "Sends ICMP Echo Requests and measures round-trip time (RTT) and loss.",
         """PING 192.168.1.20 (192.168.1.20) 56(84) bytes of data.
64 bytes from 192.168.1.20: icmp_seq=1 ttl=64 time=0.42 ms
64 bytes from 192.168.1.20: icmp_seq=2 ttl=64 time=0.39 ms
--- 192.168.1.20 ping statistics ---
4 packets transmitted, 4 received, 0% packet loss, time 3004ms
rtt min/avg/max/mdev = 0.37/0.40/0.42/0.02 ms""",
         "56 data bytes + 8 ICMP header = 64 B, +20 IP = 84 B. <b>ttl=64</b> suggests a Linux host on the same subnet. 0% loss proves L2/L3 connectivity."),
        ("ss -tuln", "Socket statistics (modern replacement for netstat). -t TCP, -u UDP, -l listening, -n numeric, -p process, -a all.",
         """Netid State  Recv-Q Send-Q  Local Address:Port  Peer Address:Port
udp   UNCONN 0      0           0.0.0.0:6000       0.0.0.0:*
tcp   LISTEN 0      1           0.0.0.0:5000       0.0.0.0:*
tcp   LISTEN 0      4096      127.0.0.53%lo:53     0.0.0.0:*""",
         "Shows which services listen on which ports. TCP shows <b>LISTEN</b>/ESTAB states; UDP is stateless, shown as <b>UNCONN</b>. <font face='Courier'>ss -tunap</font> adds the owning process; <font face='Courier'>ss -s</font> prints summary counts."),
        ("netstat -tuln / netstat -rn", "Legacy tool (net-tools package) with similar output: listening sockets (-tuln), routing table (-rn), interface stats (-i).",
         """Proto Recv-Q Send-Q Local Address   Foreign Address  State
tcp        0      0 0.0.0.0:5000    0.0.0.0:*        LISTEN
udp        0      0 0.0.0.0:6000    0.0.0.0:*

Destination  Gateway      Genmask         Flags  Iface
0.0.0.0      192.168.1.1  0.0.0.0         UG     eth0
192.168.1.0  0.0.0.0      255.255.255.0   U      eth0""",
         "Install with <font face='Courier'>sudo apt install net-tools</font> if missing. Flag <b>U</b> = route up, <b>G</b> = via gateway."),
        ("hostname -I", "Prints all IP addresses of the host (excluding loopback) on one line.",
         "192.168.1.10 fe80::a00:27ff:feaa:bb01",
         "Quick way to find your own IP to give to the other machine; <font face='Courier'>hostname -i</font> uses name resolution and may return 127.0.1.1."),
    ]
    for cmd, purpose, out, expl in tools:
        s += [KeepTogether([P(f"<font face='Courier'><b>$ {cmd}</b></font>", H2), P("<b>Purpose:</b> " + purpose),
                            code(out), P("<b>Reading the output:</b> " + expl)])]

    s += [P("5. Conclusion", H1),
          P("Ethernet delivers frames between MAC addresses on one link; IPv4 provides logical addressing and routing between networks; ARP "
            "glues the two by mapping IP to MAC; ICMP reports status and errors; TCP and UDP provide process-to-process communication via "
            "ports with reliable or best-effort semantics. Linux tools (ip, ss, ping, arp/ip neigh, netstat, hostname) expose each of these "
            "layers, and Wireshark makes the on-the-wire behaviour visible, as shown in the Analysis Report."),
          P("References: IEEE 802.3; RFC 791 (IPv4), RFC 792 (ICMP), RFC 826 (ARP), RFC 768 (UDP), RFC 9293 (TCP); man pages ip(8), ss(8), ping(8), netstat(8).", SM)]
    build("Study_Report.pdf", s, "Study Report - Ethernet Communication Investigation")

# =====================================================================
# ANALYSIS REPORT
# =====================================================================
def shot(name, w=16.5*cm):
    from PIL import Image as PI
    path = os.path.join(SHOTS, name); iw, ih = PI.open(path).size
    return Image(path, width=w, height=w * ih / iw)

def analysis():
    s = cover("Analysis Report", "Wireshark traffic analysis: ARP, ICMP, TCP, UDP")
    s += [P("1. Test setup", H1),
          table([["Item", "Value"],
                 ["Client", "192.168.1.10/24, MAC 08:00:27:aa:bb:01, interface eth0"],
                 ["Server", "192.168.1.20/24, MAC 08:00:27:cc:dd:02"],
                 ["Gateway", "192.168.1.1, MAC 52:54:00:12:35:01"],
                 ["Tools", "Wireshark (GUI analysis), tcpdump (capture), ping, Python 3 socket programs in <font face='Courier'>scripts/</font>"],
                 ["Capture files", "wireshark/arp_capture.pcapng, icmp_capture.pcapng, tcp_capture.pcapng, udp_capture.pcapng"],
                 ["Display filters", "arp | icmp | tcp.port == 5000 | udp.port == 6000"]],
                [3.5*cm, 13.5*cm]),
          P("Method: for each activity, capture was started on the interface, traffic was generated "
            "(<font face='Courier'>sudo bash scripts/capture_all.sh &lt;iface&gt; &lt;peer_ip&gt;</font>), capture was stopped, and packets were inspected in Wireshark "
            "(packet list, details and bytes panes).")]

    # Activity 1
    s += [P("2. Activity 1 &ndash; ARP analysis", H1), shot("arp_analysis.png"), Spacer(1, 4),
          table([["#", "Source MAC &rarr; Dest MAC", "Opcode", "Content", "Observation"],
                 ["1", "08:00:27:aa:bb:01 &rarr; <b>ff:ff:ff:ff:ff:ff</b>", "request (1)", "Who has 192.168.1.20? Tell 192.168.1.10", "Broadcast to every host on the LAN; target MAC field is 00:00:00:00:00:00 (unknown)."],
                 ["2", "08:00:27:cc:dd:02 &rarr; 08:00:27:aa:bb:01", "reply (2)", "192.168.1.20 is at 08:00:27:cc:dd:02", "Unicast reply from the owner of the IP; sender MAC field carries the answer."]],
                [0.7*cm, 4.6*cm, 1.8*cm, 4.5*cm, 5.4*cm]), Spacer(1, 4),
          P("<b>MAC address resolution process.</b> (1) The client wants to send an IP packet to 192.168.1.20 and finds it on its own subnet "
            "(<font face='Courier'>ip route</font>). (2) It checks the neighbour cache; no entry exists. (3) It broadcasts an ARP request. (4) Every host receives it, "
            "but only the host owning 192.168.1.20 answers. (5) The reply is unicast to the client, which stores 192.168.1.20 &rarr; 08:00:27:cc:dd:02 "
            "in its cache and (6) can now build the Ethernet header. Packets 3&ndash;4 repeat the process for the gateway 192.168.1.1. "
            "EtherType is 0x0806; the ARP payload is 28 bytes (the NIC pads the frame to 60 B on the wire).")]

    # Activity 2
    s += [PageBreak(), P("3. Activity 2 &ndash; ICMP analysis", H1), shot("icmp_analysis.png"), Spacer(1, 4),
          table([["Pair", "Type / Code", "Source IP", "Destination IP", "ID / Seq", "TTL", "Length"],
                 ["1 (pkts 1&ndash;2)", "Echo Request 8/0, Echo Reply 0/0", "192.168.1.10 / 192.168.1.20", "192.168.1.20 / 192.168.1.10", "0x1a2b / 1", "64", "98 B"],
                 ["2&ndash;4", "same", "same", "same", "0x1a2b / 2, 3, 4", "64", "98 B"]],
                [2.4*cm, 3.6*cm, 2.8*cm, 2.8*cm, 2.4*cm, 1.0*cm, 2.0*cm]), Spacer(1, 4),
          P("Every Echo Request (type 8) from 192.168.1.10 to 192.168.1.20 is answered by an Echo Reply (type 0) whose source and destination IPs are swapped. "
            "The reply keeps the same identifier and sequence number and returns the data unchanged, so ping can match replies to requests and compute RTT. "
            "Packets are one second apart (default ping interval). The Ethernet destination MAC is the target's MAC (learned by ARP), "
            "and ICMP rides directly in IP (protocol 1) with no ports involved. Frame size: 14 (Ethernet) + 20 (IP) + 8 (ICMP header) + 56 (data) = 98 B.")]

    # Activity 3
    s += [PageBreak(), P("4. Activity 3 &ndash; TCP analysis", H1), shot("tcp_analysis.png"), Spacer(1, 4),
          table([["Pkt", "Direction", "Flags", "Seq / Ack", "Meaning"],
                 ["1", "C &rarr; S", "SYN", "Seq=1000, Ack=0", "<b>Handshake step 1</b>: client proposes initial sequence number; advertises MSS 1460, SACK, window scale."],
                 ["2", "S &rarr; C", "SYN, ACK", "Seq=5000, Ack=1001", "<b>Step 2</b>: server accepts, sends its own ISN and acknowledges client ISN+1."],
                 ["3", "C &rarr; S", "ACK", "Seq=1001, Ack=5001", "<b>Step 3</b>: client acknowledges the server ISN+1; connection ESTABLISHED."],
                 ["4", "C &rarr; S", "PSH, ACK", "Seq=1001, Len=38", "<b>Data</b>: &ldquo;Hello server, this is client over TCP&rdquo;."],
                 ["5", "S &rarr; C", "ACK", "Ack=1039", "Server acknowledges 38 bytes (1001+38)."],
                 ["6", "S &rarr; C", "PSH, ACK", "Seq=5001, Len=34", "<b>Data</b>: &ldquo;ACK from server: message received&rdquo;."],
                 ["7", "C &rarr; S", "ACK", "Ack=5035", "Client acknowledges 34 bytes (5001+34)."],
                 ["8&ndash;11", "both", "FIN/ACK, ACK, FIN/ACK, ACK", "&mdash;", "<b>Teardown</b>: each side closes its direction (four-way)."]],
                [1.3*cm, 1.8*cm, 2.8*cm, 3.2*cm, 7.9*cm]), Spacer(1, 4),
          table([["Item", "Value"], ["Source port (client)", "49152 (ephemeral, assigned by the OS)"],
                 ["Destination port (server)", "5000 (well-defined by the server program)"],
                 ["Flow identification", "(TCP, 192.168.1.10:49152, 192.168.1.20:5000)"],
                 ["Useful Wireshark views", "Statistics &rarr; Conversations; right-click &rarr; Follow &rarr; TCP Stream; Statistics &rarr; Flow Graph"]],
                [4.5*cm, 12.5*cm])]

    # Activity 4
    s += [PageBreak(), P("5. Activity 4 &ndash; UDP analysis", H1), shot("udp_analysis.png"), Spacer(1, 4),
          table([["Item", "Observation"],
                 ["Source port", "50000 (client) &rarr; 6000 (server); the reply swaps them"],
                 ["Destination port", "6000 (server) / 50000 (client reply)"],
                 ["Payload transfer", "Datagrams carry ASCII payloads PING-n / PONG-n (22 bytes each); UDP length = 8 + 22 = 30"],
                 ["Connectionless", "The very first packet already carries data &mdash; no SYN/ACK, no handshake, no FIN. Each datagram is independent; "
                                    "if one were lost, nothing would be retransmitted. Frame size 64 B (14 + 20 + 8 + 22)."]],
                [3.5*cm, 13.5*cm])]

    # Analysis tasks
    s += [PageBreak(), P("6. Analysis tasks", H1),
          P("6.1 Difference between MAC and IP addresses", H2),
          table([["", "MAC address", "IP address (IPv4)"],
                 ["OSI layer", "Layer 2 (data link)", "Layer 3 (network)"],
                 ["Length / format", "48 bits, hex (08:00:27:aa:bb:01)", "32 bits, dotted decimal (192.168.1.10)"],
                 ["Assigned by", "Manufacturer (burned in; can be overridden)", "Administrator or DHCP; changes with network"],
                 ["Scope", "Local link only; rewritten at every router hop", "End-to-end, kept unchanged across routers (without NAT)"],
                 ["Purpose", "Identify an interface on a LAN segment", "Identify a host/network logically and enable routing"],
                 ["Resolved by", "ARP maps IP &rarr; MAC", "DNS maps name &rarr; IP"]], [3.2*cm, 6.9*cm, 6.9*cm]),
          P("6.2 Difference between TCP and UDP", H2),
          table([["", "TCP", "UDP"],
                 ["Connection", "Connection-oriented (3-way handshake)", "Connectionless"],
                 ["Reliability", "Acknowledgements, retransmission, ordered delivery", "Best effort; loss, duplication and reordering possible"],
                 ["Header", "20&ndash;60 bytes", "8 bytes"],
                 ["Flow / congestion control", "Yes (window, congestion algorithms)", "No"],
                 ["Data model", "Byte stream (no message boundaries)", "Datagrams (message boundaries preserved)"],
                 ["Typical use", "HTTP(S), SSH, file transfer, diagnostics over DoIP", "DNS, DHCP, streaming, SOME/IP-SD and events, time sync"]], [3.2*cm, 6.9*cm, 6.9*cm]),
          P("6.3 Purpose of the ARP protocol", H2),
          P("ARP maps an IPv4 address to the MAC address needed to build the Ethernet header, because Ethernet delivers frames by MAC address while applications and "
            "routing use IP addresses. It uses a broadcast request and unicast reply (Activity 1) and caches results to avoid repeated broadcasts. "
            "For off-subnet destinations ARP resolves the <i>gateway's</i> MAC, not the remote host's. ARP has no authentication, which makes ARP spoofing possible; "
            "static entries, dynamic ARP inspection or switch port security are mitigations."),
          P("6.4 Packet flow during a ping operation", H2)]
    s += bullets([
        "<b>Application:</b> <font face='Courier'>ping 192.168.1.20</font> builds an ICMP Echo Request (type 8, id, seq, 56 B data).",
        "<b>Routing decision:</b> destination is in 192.168.1.0/24, so it is sent directly through eth0 (not via the gateway).",
        "<b>ARP (if cache empty):</b> broadcast &ldquo;Who has 192.168.1.20?&rdquo;, receive reply, cache MAC.",
        "<b>IP:</b> header added (src 192.168.1.10, dst 192.168.1.20, protocol 1, TTL 64).",
        "<b>Ethernet:</b> header added (dst 08:00:27:cc:dd:02, src 08:00:27:aa:bb:01, EtherType 0x0800) and FCS appended; frame sent on the wire.",
        "<b>Target:</b> NIC accepts the frame (MAC matches) &rarr; IP layer (address matches, protocol 1) &rarr; ICMP generates an Echo Reply copying id/seq/data.",
        "<b>Return path:</b> reply is encapsulated with swapped addresses (the target already knows the client's MAC from the request/ARP).",
        "<b>Client:</b> matches the reply by id/seq, computes RTT and prints <i>time=&hellip; ms</i>; repeats every second."])
    s += [P("6.5 Ethernet frame structure", H2),
          P("See Study Report section 3.1. Observed example (TCP SYN, packet 1): "
            "<font face='Courier'>08:00:27:cc:dd:02 | 08:00:27:aa:bb:01 | 08 00 | IPv4 packet (52 B) </font> &rarr; destination MAC, source MAC, EtherType 0x0800 (IPv4), payload. "
            "Preamble, SFD and FCS are added/removed by the NIC hardware and are not captured, so Wireshark shows 66 bytes (14 + 52). "
            "ARP frames use EtherType 0x0806 and a broadcast destination in requests."),
          field_diagram([("Dst MAC 08:00:27:cc:dd:02", 6), ("Src MAC 08:00:27:aa:bb:01", 6), ("Type 0x0800", 3), ("IPv4 header 20 B", 5), ("TCP header 32 B", 6)]),
          P("6.6 Encapsulation and de-encapsulation", H2),
          table([["Step", "Sender (encapsulation)", "Receiver (de-encapsulation)"],
                 ["Application", "Data: &ldquo;Hello server&hellip;&rdquo; (38 B)", "Application receives the 38 B via recv()"],
                 ["Transport", "+ TCP header (ports 49152 &rarr; 5000, seq/ack, flags) = segment", "Checks checksum, finds socket by port 5000, strips TCP header, orders data"],
                 ["Network", "+ IPv4 header (src/dst IP, protocol 6, TTL) = packet", "Checks destination IP and protocol field, strips IP header"],
                 ["Data link", "+ Ethernet header (MACs, EtherType) + FCS = frame", "Checks destination MAC and FCS, strips Ethernet header"],
                 ["Physical", "Frame transmitted as bits", "Bits received and assembled into a frame"]],
                [2.6*cm, 7.2*cm, 7.2*cm]),
          P("Sizes for the first data packet (packet 4): 14 Ethernet + 20 IPv4 + 20 TCP + 38 data = 92 B frame.", SM)]

    # Validation
    s += [PageBreak(), P("7. Validation", H1),
          table([["Validation activity", "Evidence", "Result"],
                 ["Successful network connectivity", "ping 4/4 replies, 0% loss (icmp_capture.pcapng, logs/linux_commands_output.txt)", "PASS"],
                 ["Successful packet capture", "Four .pcapng files containing 4, 8, 11 and 6 packets", "PASS"],
                 ["ARP identified", "Request (broadcast) + reply (unicast), EtherType 0x0806", "PASS"],
                 ["ICMP identified", "4 echo request/reply pairs, type 8 and 0, ids/seq matched", "PASS"],
                 ["TCP identified", "SYN, SYN-ACK, ACK; data in both directions; FIN teardown", "PASS"],
                 ["UDP identified", "3 request/response datagram pairs, no handshake", "PASS"],
                 ["Correct field interpretation", "Addresses, ports, flags, seq/ack, opcode and type values tabulated in sections 2&ndash;5", "PASS"]],
                [4.8*cm, 10.2*cm, 2*cm]),
          P("8. Troubleshooting guide (Linux)", H1),
          table([["Symptom", "Check", "Command"],
                 ["No connectivity at all", "Interface up? IP assigned?", "ip -br addr ; ip link set eth0 up"],
                 ["Can ping IP but not other subnets", "Default route / gateway", "ip route ; ping 192.168.1.1"],
                 ["Same-subnet host unreachable", "ARP resolved? (FAILED/INCOMPLETE)", "ip neigh ; sudo tcpdump -ni eth0 arp"],
                 ["TCP connection refused / times out", "Is server listening? Firewall?", "ss -tuln ; sudo iptables -L / nft list ruleset"],
                 ["UDP seems to &ldquo;lose&rdquo; data", "Expected: no retransmission; check firewall and buffers", "ss -u -a ; netstat -su"],
                 ["Wireshark shows nothing", "Wrong interface, missing privileges", "sudo usermod -aG wireshark $USER ; pick correct iface"]],
                [4.6*cm, 6.2*cm, 6.2*cm]),
          P("9. Conclusion", H1),
          P("The captures confirm the expected behaviour of each protocol: ARP resolves MAC addresses by broadcast/unicast exchange, ICMP echo verifies "
            "reachability, TCP establishes and tears down reliable connections with a handshake and sequence/acknowledgement tracking, and UDP exchanges "
            "independent datagrams without any connection state. Understanding these fundamentals is the foundation for debugging and designing higher-level "
            "automotive Ethernet protocols.")]
    build("Analysis_Report.pdf", s, "Analysis Report - Ethernet Communication Investigation")

if __name__ == "__main__":
    os.makedirs(DOCS, exist_ok=True); study(); analysis()
