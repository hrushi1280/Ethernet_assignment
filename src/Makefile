CC      ?= gcc
CFLAGS  ?= -Wall -Wextra -O2 -std=gnu99
LDLIBS  := -lm

TARGETS := vehicle_ecu dashboard_ecu

all: $(TARGETS)

vehicle_ecu: vehicle_ecu.c
	$(CC) $(CFLAGS) -o $@ $< $(LDLIBS)

dashboard_ecu: dashboard_ecu.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f $(TARGETS)

.PHONY: all clean
