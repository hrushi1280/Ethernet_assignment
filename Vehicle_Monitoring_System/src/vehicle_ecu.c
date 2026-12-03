/*
 * vehicle_ecu.c - Vehicle ECU (sender)
 *
 * Periodically generates simulated vehicle data and sends it to the
 * Dashboard ECU over Ethernet using either UDP or TCP sockets.
 *
 * Message format (ASCII, one message per line, terminated by '\n'):
 *   seq=<n>;ts=<unix time>;speed=<km/h>;rpm=<rpm>;steer=<deg>;temp=<degC>\n
 *
 * Usage:
 *   ./vehicle_ecu -p udp|tcp [-i dest_ip] [-P port] [-t interval_sec]
 *                 [-n count] [-r connect_retries]
 *
 * Examples:
 *   ./vehicle_ecu -p udp                  # UDP to 127.0.0.1:5000, forever
 *   ./vehicle_ecu -p tcp -n 10            # TCP, send 10 messages then close
 *   ./vehicle_ecu -p udp -i 192.168.1.50  # another host/interface
 */

#include <arpa/inet.h>
#include <errno.h>
#include <math.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#define DEFAULT_IP    "127.0.0.1"
#define DEFAULT_PORT  5000
#define CONNECT_TMO_S 3          /* TCP connect timeout in seconds */

static volatile sig_atomic_t g_running = 1;

static void on_signal(int sig)
{
    (void)sig;
    g_running = 0;
}

static void usage(const char *prog)
{
    fprintf(stderr,
        "Usage: %s -p udp|tcp [-i dest_ip] [-P port] [-t interval_sec]\n"
        "          [-n count (0 = forever)] [-r connect_retries]\n", prog);
}

/* ---- Simple vehicle model ------------------------------------------ */
typedef struct {
    double speed;   /* km/h   */
    int    rpm;     /* rev/min */
    double steer;   /* degrees, negative = left */
    double temp;    /* coolant temperature, degC */
} vehicle_t;

static void vehicle_update(vehicle_t *v, unsigned seq)
{
    /* speed: slow random walk between 0 and 120 km/h */
    v->speed += ((rand() % 2001) - 1000) / 250.0;     /* +/- 4 km/h */
    if (v->speed < 0.0)   v->speed = 0.0;
    if (v->speed > 120.0) v->speed = 120.0;

    /* rpm: idle 800 + proportional to speed, small jitter */
    v->rpm = 800 + (int)(v->speed * 32.0) + (rand() % 101) - 50;

    /* steering: smooth sine wave, +/- 30 degrees */
    v->steer = 30.0 * sin(seq * 0.3);

    /* coolant temp: warms up towards 90 C */
    if (v->temp < 90.0) v->temp += 0.5;
}

static int format_message(char *buf, size_t len, unsigned seq, const vehicle_t *v)
{
    return snprintf(buf, len,
        "seq=%u;ts=%ld;speed=%.1f;rpm=%d;steer=%.1f;temp=%.1f\n",
        seq, (long)time(NULL), v->speed, v->rpm, v->steer, v->temp);
}

/* ---- TCP connect with timeout and retry ----------------------------- */
static int tcp_connect(const struct sockaddr_in *addr, int retries)
{
    for (int attempt = 1; attempt <= retries + 1 && g_running; attempt++) {
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        if (fd < 0) {
            perror("socket");
            return -1;
        }
        struct timeval tv = { CONNECT_TMO_S, 0 };
        setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);

        if (connect(fd, (const struct sockaddr *)addr, sizeof *addr) == 0)
            return fd;

        int err = errno;
        const char *why =
            (err == ECONNREFUSED) ? "connection refused (Dashboard ECU not running?)" :
            (err == EINPROGRESS || err == EAGAIN || err == ETIMEDOUT)
                                  ? "timed out (host unreachable?)" :
                                    strerror(err);
        fprintf(stderr, "[Vehicle ECU] TCP connect attempt %d/%d failed: %s\n",
                attempt, retries + 1, why);
        close(fd);
        if (attempt <= retries)
            sleep(1);
    }
    return -1;
}

int main(int argc, char **argv)
{
    const char *proto = NULL;
    const char *ip    = DEFAULT_IP;
    int    port       = DEFAULT_PORT;
    double interval   = 1.0;
    long   count      = 0;
    int    retries    = 2;
    int    opt;

    setvbuf(stdout, NULL, _IOLBF, 0);   /* line-buffered even when redirected */

    while ((opt = getopt(argc, argv, "p:i:P:t:n:r:h")) != -1) {
        switch (opt) {
        case 'p': proto   = optarg;        break;
        case 'i': ip      = optarg;        break;
        case 'P': port    = atoi(optarg);  break;
        case 't': interval = atof(optarg); break;
        case 'n': count   = atol(optarg);  break;
        case 'r': retries = atoi(optarg);  break;
        default:  usage(argv[0]); return 1;
        }
    }
    if (!proto || (strcmp(proto, "udp") && strcmp(proto, "tcp"))) {
        usage(argv[0]);
        return 1;
    }
    if (port <= 0 || port > 65535 || interval <= 0.0) {
        fprintf(stderr, "[Vehicle ECU] invalid port or interval\n");
        return 1;
    }

    struct sockaddr_in dest;
    memset(&dest, 0, sizeof dest);
    dest.sin_family = AF_INET;
    dest.sin_port   = htons((uint16_t)port);
    if (inet_pton(AF_INET, ip, &dest.sin_addr) != 1) {
        fprintf(stderr, "[Vehicle ECU] ERROR: '%s' is not a valid IPv4 address\n", ip);
        return 1;
    }

    /* Do not die on SIGPIPE when the TCP peer disappears; handle EPIPE instead */
    signal(SIGPIPE, SIG_IGN);
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;
    sigaction(SIGINT,  &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    int use_tcp = (strcmp(proto, "tcp") == 0);
    int fd;

    if (use_tcp) {
        printf("[Vehicle ECU] TCP mode, connecting to %s:%d ...\n", ip, port);
        fd = tcp_connect(&dest, retries);
        if (fd < 0) {
            fprintf(stderr, "[Vehicle ECU] could not connect, giving up\n");
            return 2;
        }
        printf("[Vehicle ECU] connected\n");
    } else {
        fd = socket(AF_INET, SOCK_DGRAM, 0);
        if (fd < 0) {
            perror("socket");
            return 1;
        }
        /*
         * connect() on a UDP socket sends nothing. It only stores the peer
         * address so that ICMP "port unreachable" replies are reported back
         * to us as ECONNREFUSED on a later send().
         */
        if (connect(fd, (struct sockaddr *)&dest, sizeof dest) < 0) {
            fprintf(stderr, "[Vehicle ECU] UDP connect: %s\n", strerror(errno));
            close(fd);
            return 1;
        }
        printf("[Vehicle ECU] UDP mode, sending to %s:%d\n", ip, port);
    }

    srand((unsigned)time(NULL));
    vehicle_t veh = { 30.0, 800, 0.0, 25.0 };
    unsigned seq = 0;
    unsigned sent = 0, errors = 0;
    char msg[160];

    while (g_running && (count == 0 || (long)seq < count)) {
        seq++;
        vehicle_update(&veh, seq);
        int len = format_message(msg, sizeof msg, seq, &veh);

        ssize_t n = send(fd, msg, (size_t)len, use_tcp ? MSG_NOSIGNAL : 0);
        if (n < 0 && !use_tcp && errno == ECONNREFUSED) {
            /*
             * UDP has no connection, so the kernel can only tell us about an
             * ICMP "port unreachable" caused by an EARLIER datagram, and it
             * does so by failing this send() (the datagram is discarded).
             * Report it, then retry once so this cycle's data is really sent.
             */
            errors++;
            fprintf(stderr, "[Vehicle ECU] WARNING: ICMP port unreachable for an "
                    "earlier datagram (Dashboard ECU not running?)\n");
            n = send(fd, msg, (size_t)len, 0);
        }
        if (n < 0) {
            errors++;
            if (errno == ECONNREFUSED) {
                fprintf(stderr, "[Vehicle ECU] seq=%u send failed: ICMP port "
                        "unreachable (Dashboard ECU not running?)\n", seq);
            } else if (errno == EPIPE || errno == ECONNRESET) {
                fprintf(stderr, "[Vehicle ECU] seq=%u TCP connection lost (%s)\n",
                        seq, strerror(errno));
                break;
            } else {
                /* e.g. ENETUNREACH: report and keep trying, route may return */
                fprintf(stderr, "[Vehicle ECU] seq=%u send failed: %s\n",
                        seq, strerror(errno));
            }
        } else {
            sent++;
            printf("[Vehicle ECU] sent  seq=%-4u speed=%5.1f km/h  rpm=%4d  "
                   "steer=%6.1f deg  temp=%4.1f C\n",
                   seq, veh.speed, veh.rpm, veh.steer, veh.temp);
        }
        fflush(stdout);

        /* sleep for the interval, but wake early on Ctrl+C */
        struct timespec ts;
        ts.tv_sec  = (time_t)interval;
        ts.tv_nsec = (long)((interval - (double)ts.tv_sec) * 1e9);
        nanosleep(&ts, NULL);
    }

    if (use_tcp)
        shutdown(fd, SHUT_WR);      /* sends FIN: orderly connection termination */
    close(fd);

    printf("[Vehicle ECU] stopped. messages sent=%u, send errors=%u\n", sent, errors);
    return errors && !sent ? 3 : 0;
}
