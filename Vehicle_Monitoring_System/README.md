# Ethernet-Based Vehicle Monitoring System (Linux Sockets, TCP and UDP)

A small C project where a **Vehicle ECU** program sends vehicle data (speed, engine RPM, steering angle, plus coolant temperature) over Ethernet to a **Dashboard ECU** program that displays it. Both programs run on the same Ubuntu machine in separate terminals. The same system is implemented with **UDP** and with **TCP**, and the traffic is analysed in packet captures and compared.

```
Vehicle ECU  --(Ethernet: UDP or TCP, port 5000)-->  Dashboard ECU
```

## Repository layout

```
README.md
docs/
  Design_Document.pdf       architecture, flow diagrams, message format, design decisions
  Validation_Report.pdf     traffic analysis + scenarios 1-5 with results
  TCP_UDP_Comparison.pdf    comparison table and measurements
src/
  vehicle_ecu.c             sender (UDP/TCP client)
  dashboard_ecu.c           receiver (UDP/TCP server)
  Makefile
screenshots/                diagrams, terminal output and packet-list images
wireshark/
  udp_capture.pcapng        scenario 1, UDP
  tcp_capture.pcapng        scenario 1, TCP
  scenario2_dashboard_down.pcapng
  scenario4_wrong_ip.pcapng
logs/                       terminal output of every validation run
```

## Build

Needs only `gcc` and `make` (Ubuntu: `sudo apt install build-essential`).

```bash
cd src
make
```

## Run

Start the **dashboard first**, then the vehicle, each in its own terminal.

```bash
# UDP
./dashboard_ecu -p udp          # terminal 1
./vehicle_ecu   -p udp          # terminal 2

# TCP
./dashboard_ecu -p tcp          # terminal 1
./vehicle_ecu   -p tcp          # terminal 2
```

Stop either program with `Ctrl+C`; the dashboard prints a summary (received / lost / out of order / malformed).

| Program | Option | Meaning | Default |
|---|---|---|---|
| vehicle_ecu | `-p udp\|tcp` | protocol (required) | - |
| | `-i IP` | destination IP | 127.0.0.1 |
| | `-P port` | destination port | 5000 |
| | `-t sec` | send interval | 1.0 |
| | `-n count` | number of messages, 0 = forever | 0 |
| | `-r n` | TCP connect retries | 2 |
| dashboard_ecu | `-p udp\|tcp` | protocol (required) | - |
| | `-b IP` | address to bind | 0.0.0.0 |
| | `-P port` | port | 5000 |
| | `-1` | TCP: serve one connection, then exit | off |

Message format (one ASCII line, readable in Wireshark):

```
seq=1;ts=1796294118;speed=33.6;rpm=1917;steer=8.9;temp=25.5
```

## Validation scenarios (how to reproduce)

| # | Scenario | How |
|---|---|---|
| 1 | Normal communication | Start dashboard, then `./vehicle_ecu -p udp -n 10` (and the same with `tcp`) |
| 2 | Dashboard not running | Only run `./vehicle_ecu -p udp -n 5`, then `./vehicle_ecu -p tcp -n 5` |
| 3 | Long duration | `./vehicle_ecu -p udp -n 0` and leave it running, or `-t 0.005 -n 6000` for a stress run |
| 4 | Invalid IP | `./vehicle_ecu -p udp -i 999.1.1.1`; or dashboard `-b 127.0.0.1` with vehicle `-i 127.0.0.2` |
| 5 | TCP vs UDP | Compare the two captures and `docs/TCP_UDP_Comparison.pdf` |

## Results in short

* Scenario 1: 10/10 messages received over UDP and over TCP.
* Scenario 3: 120/120 messages (120 s) and 6000/6000 messages (stress run) with no loss for both protocols. This is on the loopback interface, so it says little about UDP loss on a real network.
* UDP, 10 messages: 10 packets, 1029 bytes on the wire. TCP, same messages: 26 packets, 2341 bytes (3-way handshake, a data segment plus an ACK per message, FIN teardown).
* Dashboard not running: TCP fails immediately with "connection refused"; UDP only gets ICMP "port unreachable" warnings and keeps going.

See `docs/Validation_Report.pdf` for details.

## Capturing with Wireshark

Choose the interface **Loopback: lo**, capture filter `port 5000`, start the capture, run the two programs, stop and save as `.pcapng`. Display filters: `udp.port == 5000`, `tcp.port == 5000`.

The `.pcapng` files in this repository were recorded on `lo` with a small raw-socket capture script (tcpdump was not available on the test machine). They open normally in Wireshark. The images in `screenshots/` named `*_packet_list.png` and `*_terminals.png` were rendered from these captures and logs, they are not screenshots of the Wireshark window.

## Notes

* The TCP receiver splits the byte stream at `\n`, because TCP does not keep message boundaries.
* The UDP sender uses `connect()` on its socket so that ICMP errors are reported back to it.
* IPv4 only, one TCP client at a time.
