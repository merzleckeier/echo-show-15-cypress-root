CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra

all: uurb uctlreq

uurb: uurb.c
	$(CC) $(CFLAGS) -o $@ $<

uctlreq: uctlreq.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f uurb uctlreq

.PHONY: all clean
