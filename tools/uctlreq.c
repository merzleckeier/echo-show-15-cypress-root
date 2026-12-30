/*
 * uctlreq - one synchronous USB control transfer via USBDEVFS_CONTROL.
 *
 * Usage: uctlreq <devpath> <len> <bRequestType> <bRequest> <wValue> <wIndex> [outfile]
 *
 * Used by cypress_fastboot.py for the standard GET_DESCRIPTOR (config) read
 * after the fake descriptor pointer is installed and for the vendor request
 * that triggers f->setup.
 *
 * Build: cc -O2 -Wall -Wextra -o uctlreq uctlreq.c
 */
#include <errno.h>
#include <fcntl.h>
#include <linux/usbdevice_fs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc < 7) {
        fprintf(stderr,
                "usage: %s devpath len bRequestType bRequest wValue wIndex [outfile]\n",
                argv[0]);
        return 1;
    }
    const char *path = argv[1];
    int len = (int)strtol(argv[2], NULL, 0);
    int rt = (int)strtol(argv[3], NULL, 0);
    int req = (int)strtol(argv[4], NULL, 0);
    int val = (int)strtol(argv[5], NULL, 0);
    int idx = (int)strtol(argv[6], NULL, 0);
    const char *outf = argc > 7 ? argv[7] : NULL;
    if (len < 0 || len > 65535) {
        fprintf(stderr, "len out of range\n");
        return 1;
    }

    int fd = open(path, O_RDWR);
    if (fd < 0) {
        perror("open");
        return 1;
    }
    unsigned char *buf = malloc(len ? (size_t)len : 1);
    if (!buf) {
        perror("malloc");
        close(fd);
        return 1;
    }
    memset(buf, 0x41, (size_t)len);
    struct usbdevfs_ctrltransfer ctrl;
    memset(&ctrl, 0, sizeof(ctrl));
    ctrl.bRequestType = (unsigned char)rt;
    ctrl.bRequest = (unsigned char)req;
    ctrl.wValue = (unsigned short)val;
    ctrl.wIndex = (unsigned short)idx;
    ctrl.wLength = (unsigned short)len;
    ctrl.timeout = 30000;
    ctrl.data = buf;
    int r = ioctl(fd, USBDEVFS_CONTROL, &ctrl);
    if (r < 0) {
        fprintf(stderr, "CONTROL: errno=%d (%s)\n", errno, strerror(errno));
        free(buf);
        close(fd);
        return 2;
    }
    fprintf(stderr, "ok ret=%d len=%d\n", r, len);
    if (outf) {
        FILE *f = fopen(outf, "wb");
        if (!f) {
            perror("outfile");
            free(buf);
            close(fd);
            return 1;
        }
        fwrite(buf, 1, (size_t)r, f);
        fclose(f);
    }
    free(buf);
    close(fd);
    return 0;
}
