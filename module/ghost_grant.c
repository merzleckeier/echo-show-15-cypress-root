// SPDX-License-Identifier: GPL-2.0-only
/*
 * ghost_grant.c - Echo Show 15 (2nd gen, cypress) boot-time SELinux relax.
 *
 * Loaded at "on fs" by /product/etc/init/zlock.rc, early in second-stage boot.
 * It makes the kernel and the SELinux status page permissive:
 *
 *   - selinux_state is a BSS symbol and is not in kallsyms (KALLSYMS_ALL is
 *     off on this kernel), so it is found from the exported-in-kallsyms
 *     anchor sel_netif_sid:
 *
 *         selinux_state = sel_netif_sid + 0x14f4044   (stock Image, PS75751.7860N)
 *
 *     The byte at selinux_state + 1 is selinux_state.enforcing (struct
 *     selinux_state layout of Linux 5.4).  It is cleared to 0.
 *   - libselinux in userspace (init, servicemanager, property_service) reads
 *     the separate status page, so selinux_status_update_setenforce(&state, 0)
 *     is called as well.
 *
 * Only kallsyms_lookup_name is imported.  The kernel's module loader on 5.4
 * accepts an empty __versions table for modules built against vanilla 5.4.125
 * headers with the Echo's config (see README.md), and the arm64 module loader
 * requires .plt, .init.plt and .text.ftrace_trampoline sections to exist; the
 * empty placeholders below provide them.
 *
 * The userspace policy is still patched separately (payload/sepolicy.rules):
 * init, servicemanager and property_service cache their enforcing state before
 * this module loads, so the shell domain also needs the rules there.
 *
 * Tested on: Fire OS PS75751.7860N (build 0037146768516), kernel 5.4.125-ab15.
 * No warranty; flashing a boot partition payload can brick the device.
 */
#include <linux/module.h>
#include <linux/init.h>
#include <linux/types.h>
#include <linux/kallsyms.h>

__asm__(
    ".section .plt,\"ax\",@progbits\n"
    ".byte 0\n"
    ".previous\n"
    ".section .init.plt,\"ax\",@progbits\n"
    ".byte 0\n"
    ".previous\n"
    ".section .text.ftrace_trampoline,\"ax\",@progbits\n"
    ".byte 0\n"
    ".previous\n"
);

#define SEL_NETIF_DELTA 0x14f4044UL

static int __init ghost_grant_init(void)
{
    unsigned long anchor = kallsyms_lookup_name("sel_netif_sid");
    unsigned long st, fn;

    if (!anchor)
        return 0;
    st = anchor + SEL_NETIF_DELTA;
    *(volatile unsigned char *)(st + 1) = 0;

    fn = kallsyms_lookup_name("selinux_status_update_setenforce");
    if (fn)
        ((void (*)(void *, int))(void *)fn)((void *)st, 0);
    return 0;
}

static void __exit ghost_grant_exit(void) { }

module_init(ghost_grant_init);
module_exit(ghost_grant_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("cypress 7860 SELinux permissive + status page update");
