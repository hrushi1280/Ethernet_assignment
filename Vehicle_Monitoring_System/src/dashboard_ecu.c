/*
 * dashboard_ecu.c - Dashboard ECU (receiver)
 *
 * Receives vehicle data from the Vehicle ECU over UDP or TCP, parses the
 * message, and displays it. Also tracks lost / out-of-order messages using
 * the sequence number carried in every message.
 *
 * Message format (ASCII, one message per line, terminated by '\n'):
 *   seq=<n>;ts=<unix time>;speed=<km/h>;rpm=<rpm>;steer=<deg>;temp=<degC>\n
 *
 * Usage:
 *   ./dashboard_ecu -p udp|tcp [-b bind_ip] [-P port] [-1]
 *
 *   -1   (TCP only) serve a single connection and exit
 *
 * Examples:
 *   ./dashboard_ecu -p udp
 *   ./dashboard_ecu -p tcp
 */

#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#define DEFAULT_PORT 5000
#define RX_BUF_SIZE  2048
#define IDLE_WARN_S  5           /* warn if no data for this long */

static volatile sig_atomic_t g_running = 1;

static void on_signal(int sig)
{
    (void)sig;
    g_running = 0;
}

/* ---- Statistics ------------------------------------------------------ */
typedef struct {
    unsigned received;
    unsigned lost;
    unsigned out_of_order;
    unsigned bad_format;
    unsigned last_seq;
} stats_t;

static void print_summary(const stats_t *s)
{
    printf("\n[Dashboard ECU] ---- summary ----\n");
    printf("[Dashboard ECU] received      : %u\n", s->received);
    printf("[Dashboard ECU] lost (gaps)   : %u\n", s->lost);
    printf("[Dashboard ECU] out of order  : %u\n", s->out_of_order);
    printf("[Dashboard ECU] malformed     : %u\n", s->bad_format);
}

/* Parse one message and display it. Returns 0 on success. */
static int handle_message(const char *line, const char *from, stats_t *st)
{
    unsigned seq;
    long     ts;
    float    speed, steer, temp;
    int      rpm;

    if (sscanf(line, "seq=%u;ts=%ld;speed=%f;rpm=%d;steer=%f;temp=%f",
               &seq, &ts, &speed, &rpm, &steer, &temp) != 6) {
        st->bad_format++;
        fprintf(stderr, "[Dashboard ECU] malformed message from %s: \"%s\"\n",
                from, line);
        return -1;
    }

    /* sequence tracking */
    if (st->received == 0) {
        st->last_seq = seq;
    } else if (seq > st->last_seq + 1) {
        st->lost += seq - st->last_seq - 1;
        printf("[Dashboard ECU] WARNING: %u message(s) missing before seq=%u\n",
               seq - st->last_seq - 1, seq);
        st->last_seq = seq;
    } else if (seq <= st->last_seq) {
        st->out_of_order++;
        printf("[Dashboard ECU] WARNING: out-of-order/duplicate seq=%u\n", seq);
    } else {
        st->last_seq = seq;
    }
    st->received++;

    char tbuf[16];
    time_t t = (time_t)ts;
    struct tm tmv;
    localtime_r(&t, &tmv);
    strftime(tbuf, sizeof tbuf, "%H:%M:%S", &tmv);

    char row[64];
    printf("+----------------------------------------------+\n");
    snprintf(row, sizeof row, "DASHBOARD  %s  from %s", tbuf, from);
    printf("| %-44s |\n", row);
    printf("+----------------------------------------------+\n");
    snprintf(row, sizeof row, "Seq        : %u", seq);
    printf("| %-44s |\n", row);
    snprintf(row, sizeof row, "Speed      : %.1f km/h", speed);
    printf("| %-44s |\n", row);
    snprintf(row, sizeof row, "Engine RPM : %d rpm", rpm);
    printf("| %-44s |\n", row);
    snprintf(row, sizeof row, "Steering   : %.1f deg", steer);
    printf("| %-44s |\n", row);
    snprintf(row, sizeof row, "Coolant    : %.1f C", temp);
    printf("| %-44s |\n", row);
    printf("+----------------------------------------------+\n");
    fflush(stdout);
    return 0;
}

static void usage(const char *prog)
{
    fprintf(stderr, "Usage: %s -p udp|tcp [-b bind_ip] [-P port] [-1]\n", prog);
}

/* ---- UDP server ------------------------------------------------------ */
static int run_udp(int fd, stats_t *st)
{
    char buf[RX_BUF_SIZE];
    time_t last_rx = time(NULL);

    while (g_running) {
        struct sockaddr_in src;
        socklen_t slen = sizeof src;
        ssize_t n = recvfrom(fd, buf, sizeof buf - 1, 0,
                             (struct sockaddr *)&src, &slen);
        if (n < 0) {
            if (errno == EINTR) continue;
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                if (time(NULL) - last_rx >= IDLE_WARN_S) {
                    printf("[Dashboard ECU] no data for %d s ...\n", IDLE_WARN_S);
                    last_rx = time(NULL);
                }
                continue;
            }
            perror("recvfrom");
            return -1;
        }
        buf[n] = '\0';
        last_rx = time(NULL);

        char from[48];
        char ipstr[INET_ADDRSTRLEN];
        inet_ntop(AF_INET, &src.sin_addr, ipstr, sizeof ipstr);
        snprintf(from, sizeof from, "%s:%u", ipstr, ntohs(src.sin_port));

        /* one UDP datagram == one message */
        buf[strcspn(buf, "\r\n")] = '\0';
        handle_message(buf, from, st);
    }
    return 0;
}

/* ---- TCP server ------------------------------------------------------ */
/*
 * TCP is a byte stream: one recv() may return half a message or several
 * messages. We therefore accumulate bytes and split on '\n'.
 */
static void serve_client(int cfd, const char *from, stats_t *st)
{
    char   acc[RX_BUF_SIZE];
    size_t used = 0;
    time_t last_rx = time(NULL);

    while (g_running) {
        ssize_t n = recv(cfd, acc + used, sizeof acc - 1 - used, 0);
        if (n < 0) {
            if (errno == EINTR) continue;
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                if (time(NULL) - last_rx >= IDLE_WARN_S) {
                    printf("[Dashboard ECU] no data for %d s ...\n", IDLE_WARN_S);
                    last_rx = time(NULL);
                }
                continue;
            }
            fprintf(stderr, "[Dashboard ECU] recv error: %s\n", strerror(errno));
            break;
        }
        if (n == 0) {
            printf("[Dashboard ECU] %s closed the connection (FIN received)\n", from);
            break;
        }
        last_rx = time(NULL);
        used += (size_t)n;
        acc[used] = '\0';

        char *start = acc, *nl;
        while ((nl = memchr(start, '\n', used - (size_t)(start - acc))) != NULL) {
            *nl = '\0';
            handle_message(start, from, st);
            start = nl + 1;
        }
        size_t rest = used - (size_t)(start - acc);
        memmove(acc, start, rest);
        used = rest;
        if (used >= sizeof acc - 1) {        /* garbage without newline */
            st->bad_format++;
            used = 0;
        }
    }
}

static int run_tcp(int lfd, int single, stats_t *st)
{
    while (g_running) {
        struct sockaddr_in cli;
        socklen_t clen = sizeof cli;
        int cfd = accept(lfd, (struct sockaddr *)&cli, &clen);
        if (cfd < 0) {
            if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)
                continue;
            perror("accept");
            return -1;
        }
        char ipstr[INET_ADDRSTRLEN], from[48];
        inet_ntop(AF_INET, &cli.sin_addr, ipstr, sizeof ipstr);
        snprintf(from, sizeof from, "%s:%u", ipstr, ntohs(cli.sin_port));
        printf("[Dashboard ECU] connection accepted from %s\n", from);

        struct timeval tv = { 1, 0 };
        setsockopt(cfd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);

        serve_client(cfd, from, st);
        close(cfd);
        if (single) break;
        printf("[Dashboard ECU] waiting for next connection ...\n");
    }
    return 0;
}

int main(int argc, char **argv)
{
    const char *proto = NULL;
    const char *bind_ip = "0.0.0.0";
    int port = DEFAULT_PORT;
    int single = 0;
    int opt;

    setvbuf(stdout, NULL, _IOLBF, 0);   /* line-buffered even when redirected */

    while ((opt = getopt(argc, argv, "p:b:P:1h")) != -1) {
        switch (opt) {
        case 'p': proto   = optarg;       break;
        case 'b': bind_ip = optarg;       break;
        case 'P': port    = atoi(optarg); break;
        case '1': single  = 1;            break;
        default:  usage(argv[0]); return 1;
        }
    }
    if (!proto || (strcmp(proto, "udp") && strcmp(proto, "tcp"))) {
        usage(argv[0]);
        return 1;
    }
    if (port <= 0 || port > 65535) {
        fprintf(stderr, "[Dashboard ECU] invalid port\n");
        return 1;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_port   = htons((uint16_t)port);
    if (inet_pton(AF_INET, bind_ip, &addr.sin_addr) != 1) {
        fprintf(stderr, "[Dashboard ECU] ERROR: '%s' is not a valid IPv4 address\n",
                bind_ip);
        return 1;
    }

    /* no SA_RESTART so blocking calls return EINTR on Ctrl+C */
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;
    sigaction(SIGINT,  &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    int use_tcp = (strcmp(proto, "tcp") == 0);
    int fd = socket(AF_INET, use_tcp ? SOCK_STREAM : SOCK_DGRAM, 0);
    if (fd < 0) {
        perror("socket");
        return 1;
    }
    int one = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);

    if (bind(fd, (struct sockaddr *)&addr, sizeof addr) < 0) {
        fprintf(stderr, "[Dashboard ECU] bind %s:%d failed: %s\n",
                bind_ip, port, strerror(errno));
        close(fd);
        return 1;
    }

    stats_t st;
    memset(&st, 0, sizeof st);
    int rc;

    if (use_tcp) {
        if (listen(fd, 5) < 0) {
            perror("listen");
            close(fd);
            return 1;
        }
        printf("[Dashboard ECU] TCP mode, listening on %s:%d\n", bind_ip, port);
        rc = run_tcp(fd, single, &st);
    } else {
        struct timeval tv = { 1, 0 };
        setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
        printf("[Dashboard ECU] UDP mode, listening on %s:%d\n", bind_ip, port);
        rc = run_udp(fd, &st);
    }

    close(fd);
    print_summary(&st);
    return rc == 0 ? 0 : 1;
}
